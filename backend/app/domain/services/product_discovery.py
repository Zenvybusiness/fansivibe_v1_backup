"""AFC-03 — Autonomous Product Research & Discovery Engine (zero migrations, fail-closed).

Pipeline:
  AFC-02 discovery task -> deterministic research queries -> authorized source selection
  -> discovery adapter -> safe URL canonicalization -> relevance filtering -> deduplication
  -> evidence recording -> AFC-04 acquisition tasks (never published, never fabricated).

Reuses:
- `app.domain.services.source_acquisition` (SOURCE_REGISTRY, validate_safe_url)
- `app.domain.services.fashion_matching` (ProductMatchInput, classify_fashion_match)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
from typing import Any, Optional, Protocol
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.domain.services.fashion_matching import (
    ProductMatchInput,
    classify_fashion_match,
)
from app.domain.services.source_acquisition import (
    SOURCE_REGISTRY,
    get_source_capability,
    validate_safe_url,
)

ACQUISITION_TASK_SCHEMA_VERSION = "1.0"
_TRACKING_PARAM_PREFIXES = ("utm_", "aff", "ga_", "mc_")
_TRACKING_PARAMS = frozenset({
    "ref", "tag", "gclid", "fbclid", "iid", "marketplace",
    "otracker", "otracker1", "fm", "ppn", "ssid", "cid", "sr",
})
_GENERIC_STOP = frozenset({"men", "mens", "the", "and", "for", "with", "fit", "in", "inr"})


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _stable_id(prefix: str, payload: str) -> str:
    return f"{prefix}-{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:10].upper()}"


def canonicalize_product_url(
    url: str,
    *,
    allowed_domains: tuple[str, ...] = (),
) -> tuple[Optional[str], Optional[str]]:
    """Validate HTTPS/SSRF safety and strip known tracking query parameters."""
    ok, err = validate_safe_url(url, allowed_domains=allowed_domains)
    if not ok:
        return None, err or "Unsafe URL."
    parsed = urlparse(url.strip())
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in _TRACKING_PARAMS and not k.lower().startswith(_TRACKING_PARAM_PREFIXES)
    ]
    kept_params.sort()
    canonical = urlunparse((
        "https",
        (parsed.hostname or "").lower() + (f":{parsed.port}" if parsed.port and parsed.port != 443 else ""),
        parsed.path.rstrip("/") or "/",
        "",
        urlencode(kept_params),
        "",
    ))
    return canonical, None


def generate_research_queries(task: dict[str, Any]) -> list[str]:
    """Deterministic primary + broadened fallback queries from an AFC-02 discovery task."""
    sc = task.get("search_constraints") or {}
    sub = str(task.get("primary_subcategory") or "").strip().lower()
    color = str(sc.get("color") or "").replace("_", " ").strip().lower()
    fit = str(sc.get("fit") or "").strip().lower()
    style = str(sc.get("style") or "").replace("_", " ").strip().lower()
    market = str(sc.get("market") or "IN").strip()
    b_min = sc.get("budget_min_inr")
    b_max = sc.get("budget_max_inr")

    budget_part = (
        f"under INR {b_max}" if b_min in (None, 0) and b_max is not None
        else f"INR {b_min}-{b_max}" if b_min is not None and b_max is not None
        else f"from INR {b_min}" if b_min is not None
        else ""
    )

    candidates: list[str] = []
    if task.get("research_query"):
        candidates.append(str(task["research_query"]).strip())
    q_primary = " ".join(p for p in ("men", color, fit + " fit" if fit else "", style, sub, budget_part, market) if p)
    q_broader = " ".join(p for p in ("men", style, sub, market) if p)
    q_min = " ".join(p for p in ("men", sub, market) if p)
    for q in (q_primary, q_broader, q_min):
        if q and q not in candidates:
            candidates.append(q)
    return candidates


class DiscoveryAdapter(Protocol):
    source_id: str
    authorized: bool
    allowed_domains: tuple[str, ...]
    rate_limit_rpm: int

    def discover(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]: ...


class LocalCatalogueDiscoveryAdapter:
    """Authorized local fixture/catalogue discovery adapter for testing & approved local indexes."""

    def __init__(
        self,
        *,
        source_id: str,
        records: list[dict[str, Any]],
        allowed_domains: tuple[str, ...] = (),
        authorized: bool = True,
        rate_limit_rpm: int = 30,
    ) -> None:
        self.source_id = source_id
        self._records = list(records)
        self.allowed_domains = allowed_domains
        self.authorized = authorized
        self.rate_limit_rpm = rate_limit_rpm

    def discover(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        if not self.authorized:
            raise PermissionError(f"Source '{self.source_id}' is not authorized.")
        q_tokens = {t for t in query.lower().split() if t not in _GENERIC_STOP and len(t) > 1}
        scored: list[tuple[int, dict[str, Any]]] = []
        for rec in self._records:
            hay = " ".join(
                str(rec.get(k) or "") for k in ("title", "brand", "category", "subcategory", "color", "style")
            ).lower()
            hits = sum(1 for t in q_tokens if t in hay)
            if hits > 0 or not q_tokens:
                scored.append((hits, rec))
        scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("title") or "")))
        return [r for _, r in scored[:limit]]


def _category_relevant(candidate: dict[str, Any], task: dict[str, Any]) -> bool:
    want_sub = str(task.get("primary_subcategory") or "").strip().lower()
    want_cat = str(task.get("primary_category") or "").strip().lower()
    got_sub = str(candidate.get("subcategory") or "").strip().lower()
    got_cat = str(candidate.get("category") or "").strip().lower()
    title = str(candidate.get("title") or "").strip().lower()

    if got_sub and want_sub:
        if got_sub == want_sub or want_sub.rstrip("s") in got_sub or got_sub.rstrip("s") in want_sub:
            return True
        return False
    if got_cat and want_cat and got_cat != want_cat:
        return False
    sub_stem = want_sub.rstrip("s")
    return bool(sub_stem and sub_stem in title)


def _budget_compatible(price: Optional[float], constraints: dict[str, Any]) -> tuple[bool, str]:
    """Preserve uncertainty: never reject solely because price is unknown."""
    if price is None:
        return True, "budget_unknown_preserved"
    b_min = constraints.get("budget_min_inr")
    b_max = constraints.get("budget_max_inr")
    if b_min is not None and price < float(b_min):
        return False, "below_budget_min"
    if b_max is not None and price > float(b_max):
        return False, "above_budget_max"
    return True, "within_budget"


def _relevance_score(candidate: dict[str, Any], task: dict[str, Any]) -> float:
    sc = task.get("search_constraints") or {}
    text = " ".join(str(candidate.get(k) or "") for k in ("title", "brand", "color", "style", "subcategory")).lower()
    score = 0.4  # base after passing category filter
    for key in ("color", "fit", "style"):
        val = str(sc.get(key) or "").replace("_", " ").strip().lower()
        if val and val in text:
            score += 0.15
    if candidate.get("article_id") or candidate.get("gtin"):
        score += 0.1
    if candidate.get("price_inr") is not None:
        score += 0.05
    return round(min(score, 1.0), 4)


def run_discovery_task(
    task: dict[str, Any],
    *,
    adapters: Optional[list[DiscoveryAdapter]] = None,
    existing_urls: tuple[str, ...] = (),
    existing_listing_ids: tuple[str, ...] = (),
    existing_products: tuple[ProductMatchInput, ...] = (),
) -> dict[str, Any]:
    """Execute one AFC-02 discovery task across authorized adapters only."""
    queries = generate_research_queries(task)
    limits = task.get("limits") or {}
    max_attempts = max(1, int(limits.get("max_attempts") or 3))
    max_candidates = max(1, int(limits.get("max_candidates_per_task") or 5))
    constraints = task.get("search_constraints") or {}

    adapter_list = list(adapters or [])
    authorized_adapters = [a for a in adapter_list if getattr(a, "authorized", False)]
    rejected_adapters = [a.source_id for a in adapter_list if not getattr(a, "authorized", False)]

    if not authorized_adapters:
        return {
            "task_id": task.get("task_id"),
            "slot_id": task.get("slot_id"),
            "status": "SOURCE_BLOCKED",
            "queries_tried": [],
            "rejected_unauthorized_sources": rejected_adapters,
            "candidates": [],
            "acquisition_tasks": [],
            "skipped": {"unsafe_url": 0, "irrelevant": 0, "budget": 0, "duplicate": 0},
            "errors": [{"code": "NO_AUTHORIZED_SOURCE", "message": "No authorized discovery adapter available."}],
            "auto_publish_allowed": False,
        }

    seen_urls = set()
    for u in existing_urls:
        canon, _ = canonicalize_product_url(u)
        if canon:
            seen_urls.add(canon)
    seen_listings = {lid.strip().lower() for lid in existing_listing_ids if lid and lid.strip()}

    accepted: list[dict[str, Any]] = []
    acquisition_tasks: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    skipped = {"unsafe_url": 0, "irrelevant": 0, "budget": 0, "duplicate": 0}
    queries_tried: list[str] = []

    attempts_used = 0
    for adapter in authorized_adapters:
        if len(accepted) >= max_candidates or attempts_used >= max_attempts:
            break
        for query in queries:
            if len(accepted) >= max_candidates or attempts_used >= max_attempts:
                break
            attempts_used += 1
            queries_tried.append(query)
            try:
                raw_results = adapter.discover(query, limit=max_candidates)
            except Exception as exc:  # isolate source failure and continue fallback
                errors.append({
                    "source_id": adapter.source_id,
                    "code": "SOURCE_ERROR",
                    "message": str(exc)[:200],
                })
                break

            for raw in raw_results:
                if len(accepted) >= max_candidates:
                    break
                raw_url = str(raw.get("product_url") or "").strip()
                canon_url, url_err = canonicalize_product_url(raw_url, allowed_domains=adapter.allowed_domains)
                if not canon_url:
                    skipped["unsafe_url"] += 1
                    errors.append({"source_id": adapter.source_id, "code": "UNSAFE_URL", "message": url_err or "invalid"})
                    continue

                listing_id = str(raw.get("listing_id") or raw.get("source_product_id") or "").strip()
                if canon_url in seen_urls or (listing_id and listing_id.lower() in seen_listings):
                    skipped["duplicate"] += 1
                    continue

                if not _category_relevant(raw, task):
                    skipped["irrelevant"] += 1
                    continue

                price = raw.get("price_inr")
                price_val = float(price) if isinstance(price, (int, float)) else None
                budget_ok, budget_note = _budget_compatible(price_val, constraints)
                if not budget_ok:
                    skipped["budget"] += 1
                    continue

                seen_urls.add(canon_url)
                if listing_id:
                    seen_listings.add(listing_id.lower())

                # Cross-retailer match flag (never auto-merges!)
                match_hints: list[dict[str, Any]] = []
                if existing_products:
                    cand_input = ProductMatchInput(
                        source_name=adapter.source_id,
                        source_product_id=listing_id or canon_url,
                        brand=raw.get("brand"),
                        title=str(raw.get("title") or ""),
                        category=task.get("primary_category"),
                        subcategory=task.get("primary_subcategory"),
                        article_id=raw.get("article_id"),
                        gtin=raw.get("gtin"),
                        color=raw.get("color"),
                    )
                    for target in existing_products:
                        ev = classify_fashion_match(cand_input, target)
                        if ev.status in ("EXACT_MATCH", "POSSIBLE_MATCH", "CONFLICT"):
                            match_hints.append({
                                "target_source_product_id": target.source_product_id,
                                "status": ev.status,
                                "score": ev.score,
                                "auto_merge_allowed": False,
                            })

                cand_id = _stable_id("CAND", f"{adapter.source_id}:{canon_url}")
                now = _utc_now()
                cand_record = {
                    "candidate_id": cand_id,
                    "task_id": task.get("task_id"),
                    "slot_id": task.get("slot_id"),
                    "original_query": query,
                    "source_id": adapter.source_id,
                    "product_url": raw_url,
                    "canonical_url": canon_url,
                    "listing_id": listing_id or None,
                    "brand": raw.get("brand"),
                    "title": raw.get("title"),
                    "article_id": raw.get("article_id"),
                    "gtin": raw.get("gtin"),
                    "price_inr": price_val,
                    "budget_note": budget_note,
                    "relevance_score": _relevance_score(raw, task),
                    "discovered_at": now,
                    "evidence_ref": raw.get("evidence_ref") or f"{adapter.source_id}:{listing_id or cand_id}",
                    "authorization_status": "AUTHORIZED",
                    "acquisition_eligible": True,
                    "is_verified_spec": False,
                    "is_published": False,
                    "match_hints": match_hints,
                }
                accepted.append(cand_record)

                acquisition_tasks.append({
                    "schema_version": ACQUISITION_TASK_SCHEMA_VERSION,
                    "acquisition_task_id": _stable_id("ACQ", cand_id),
                    "candidate_id": cand_id,
                    "slot_id": task.get("slot_id"),
                    "source_id": adapter.source_id,
                    "source_url": canon_url,
                    "source_authorization": "AUTHORIZED",
                    "required_product_facts": list(task.get("required_product_facts") or []),
                    "required_variant_info": ["color", "size", "sku"],
                    "required_offer_info": ["price", "currency", "in_stock", "last_checked_at"],
                    "visual_requirements": ["approved_for_public_only", "no_unlicensed_rehosting"],
                    "evidence_refs": [cand_record["evidence_ref"]],
                    "limits": {"max_attempts": 2, "timeout_s": 10},
                    "failure_policy": "fail_closed_route_to_exception_queue",
                    "target_package_schema": "1.0",
                    "auto_publish_allowed": False,
                })

    if accepted:
        status = "COMPLETE" if not errors else "PARTIAL"
    elif errors and not accepted:
        status = "FAILED" if skipped["duplicate"] == 0 else "DUPLICATE_ONLY"
    elif skipped["duplicate"] > 0:
        status = "DUPLICATE_ONLY"
    else:
        status = "EMPTY"

    return {
        "task_id": task.get("task_id"),
        "slot_id": task.get("slot_id"),
        "status": status,
        "queries_tried": queries_tried,
        "rejected_unauthorized_sources": rejected_adapters,
        "candidates": accepted,
        "acquisition_tasks": acquisition_tasks,
        "skipped": skipped,
        "errors": errors,
        "auto_publish_allowed": False,
    }


def list_registered_discovery_sources() -> list[dict[str, Any]]:
    """Surface WP-03 registry statuses for AFC-03 discovery transparency (never activates blocked sources)."""
    return [
        {
            "source_id": c.source_id,
            "status": c.status,
            "authorized": c.authorized,
            "supported_modes": list(c.supported_modes),
            "rate_limit_rpm": c.rate_limit_rpm,
            "blocker_reason": c.blocker_reason,
        }
        for c in SOURCE_REGISTRY.values()
        if get_source_capability(c.source_id) is not None
    ]
