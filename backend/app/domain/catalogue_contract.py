"""Unified Catalogue V1 domain contract (VC-03 / D1, D4, D5).

Single source of truth reusing:
- `docs/architecture/validation_catalogue/VC02_CATEGORY_INVENTORY.csv`
- `docs/architecture/validation_catalogue/VC02_FIELD_DICTIONARY.csv`
- `dev_knowledge/registry.json` + authoritative archive for D1 eligibility
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Optional
import zipfile

CONTENT_FAMILIES = ("A", "B", "C", "D", "E")
REVIEW_STATUSES = (
    "pending_review",
    "approved",
    "rejected",
    "rights_check_required",
)
PUBLICATION_STATUSES = (
    "not_published",
    "published",
    "unpublished",
    "archived",
)
ASSET_ROLES = ("primary", "front", "side", "back", "detail", "swatch", "diagram")
BLOCKED_RIGHTS_STATUSES = frozenset(
    {"needs_rights_check", "rights_check_required", "rejected"}
)
AUTHORITATIVE_PRESERVED_DOCS = frozenset(
    {
        "term-fitted-top",
        "term-oxford-shirt",
        "term-pleated-trousers",
        "term-trench-coat",
        "term-wide-leg-jeans",
    }
)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_SPEC_DIR = _REPO_ROOT / "docs" / "architecture" / "validation_catalogue"
_DEV_KNOWLEDGE_DIR = _REPO_ROOT / "dev_knowledge"


@lru_cache(maxsize=1)
def load_category_inventory() -> list[dict[str, Any]]:
    path = _SPEC_DIR / "VC02_CATEGORY_INVENTORY.csv"
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(
                {
                    "domain_id": r["domain_id"],
                    "domain": r["domain"],
                    "content_family": r["content_family"],
                    "primary_category": r["primary_category"],
                    "primary_subcategory": r["primary_subcategory"],
                    "collection_code_prefix": r["collection_code_prefix"],
                    "proposed_target": int(r["proposed_target"]),
                    "first_100_target": int(r["first_100_target"]),
                    "m3_entity_kind": r["m3_entity_kind"],
                    "flutter_category": r["flutter_category"],
                    "overlapping_secondary_tags_examples": [
                        t.strip()
                        for t in (r.get("overlapping_secondary_tags_examples") or "").split(",")
                        if t.strip()
                    ],
                    "notes_and_adjustments": r.get("notes_and_adjustments", ""),
                }
            )
    return rows


@lru_cache(maxsize=1)
def load_field_dictionary() -> list[dict[str, Any]]:
    path = _SPEC_DIR / "VC02_FIELD_DICTIONARY.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def valid_category_pairs() -> set[tuple[str, str]]:
    return {
        (row["primary_category"], row["primary_subcategory"])
        for row in load_category_inventory()
    }


def classify_offer_freshness(
    *,
    price: Any,
    last_checked_at: Optional[datetime],
    now: Optional[datetime] = None,
    recent_hours: int = 24,
    max_days: int = 14,
) -> dict[str, Any]:
    """Classify manual retailer offer freshness per Founder Decision D4.

    - unverified: missing price or verification timestamp
    - fresh: <= 24h (display last verified price + timestamp)
    - aging: 24h..14d (display last recorded price + freshness warning)
    - stale: > 14d (exclude from current-price comparisons)
    """
    if price is None or last_checked_at is None:
        return {
            "freshness_status": "unverified",
            "include_in_price_comparison": False,
            "freshness_warning": "Unverified price — do not display as a verified offer.",
            "age_hours": None,
        }
    ref_now = now or datetime.now(timezone.utc)
    checked = (
        last_checked_at.replace(tzinfo=timezone.utc)
        if last_checked_at.tzinfo is None
        else last_checked_at.astimezone(timezone.utc)
    )
    age = max(timedelta(0), ref_now - checked)
    age_hours = round(age.total_seconds() / 3600.0, 2)
    if age <= timedelta(hours=recent_hours):
        return {
            "freshness_status": "fresh",
            "include_in_price_comparison": True,
            "freshness_warning": None,
            "age_hours": age_hours,
        }
    if age <= timedelta(days=max_days):
        return {
            "freshness_status": "aging",
            "include_in_price_comparison": True,
            "freshness_warning": f"Last recorded price ({int(age.total_seconds() // 86400)}d ago) — verify on retailer page.",
            "age_hours": age_hours,
        }
    return {
        "freshness_status": "stale",
        "include_in_price_comparison": False,
        "freshness_warning": f"Stale price (> {max_days} days) — excluded from current-price comparisons.",
        "age_hours": age_hours,
    }


@dataclass(frozen=True)
class KnowledgeDocIndexEntry:
    doc_id: str
    doc_type: str
    entity_kind: Optional[str]
    label: str
    authoritative_status: Optional[str]
    overlay_status: Optional[str]
    effective_status: str
    customer_eligible: bool
    source_layer: str
    canonical_id: Optional[str] = None
    version: Optional[int] = None


def _read_zip_docs(zip_path: Path) -> dict[str, dict[str, Any]]:
    docs: dict[str, dict[str, Any]] = {}
    if not zip_path.is_file():
        return docs
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".json") or name.endswith("manifest.json"):
                continue
            try:
                payload = json.loads(zf.read(name))
            except Exception:
                continue
            if isinstance(payload, dict) and payload.get("doc_id"):
                docs[str(payload["doc_id"])] = payload
    return docs


@lru_cache(maxsize=1)
def load_knowledge_eligibility_index() -> dict[str, KnowledgeDocIndexEntry]:
    """Read-only M3 eligibility index enforcing Founder Decision D1.

    Never mutates authoritative archives or dev_knowledge overlay files.
    Preserves authoritative published status for canonical docs (including
    the 5 preserved term-* docs) while keeping dev-only replacements draft.
    """
    reg_path = _DEV_KNOWLEDGE_DIR / "registry.json"
    arch_dir = _DEV_KNOWLEDGE_DIR / "archives"
    if not reg_path.is_file():
        return {}
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    auth_docs = _read_zip_docs(arch_dir / registry.get("authoritative_archive", ""))
    overlay_docs: dict[str, dict[str, Any]] = {}
    for batch in registry.get("batches", []):
        overlay_docs.update(_read_zip_docs(arch_dir / batch.get("archive", "")))

    all_ids = sorted(set(auth_docs.keys()) | set(overlay_docs.keys()))
    index: dict[str, KnowledgeDocIndexEntry] = {}
    for doc_id in all_ids:
        auth = auth_docs.get(doc_id)
        ovl = overlay_docs.get(doc_id)
        auth_status = str(auth.get("status")) if auth and auth.get("status") else None
        ovl_status = str(ovl.get("status")) if ovl and ovl.get("status") else None

        # D1: Authoritative published status is strictly preserved; dev replacements stay isolated/draft.
        if auth_status == "published":
            effective_status = "published"
            customer_eligible = True
            source_layer = "authoritative"
            chosen = auth
        elif auth is not None:
            effective_status = auth_status or "draft"
            customer_eligible = False
            source_layer = "authoritative"
            chosen = auth
        else:
            # Dev-only record: never customer-eligible.
            effective_status = ovl_status or "draft"
            customer_eligible = False
            source_layer = "dev_overlay"
            chosen = ovl or {}

        label = str(
            chosen.get("preferred_label")
            or chosen.get("label")
            or chosen.get("title")
            or chosen.get("alias")
            or doc_id
        )
        raw_ver = chosen.get("version")
        index[doc_id] = KnowledgeDocIndexEntry(
            doc_id=doc_id,
            doc_type=str(chosen.get("doc_type") or "unknown"),
            entity_kind=chosen.get("entity_kind"),
            label=label,
            authoritative_status=auth_status,
            overlay_status=ovl_status,
            effective_status=effective_status,
            customer_eligible=customer_eligible,
            source_layer=source_layer,
            canonical_id=str(chosen["canonical_id"]) if chosen.get("canonical_id") else None,
            version=raw_ver if isinstance(raw_ver, int) else None,
        )
    return index
