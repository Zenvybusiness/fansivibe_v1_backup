"""Controlled, idempotent import of approved validation visual assets.

Imports ONLY records that:
- have reviewer approval (`reviewer_decision == 'approved'`, or omitted with
  `approval_basis == 'manual_review'`),
- have no rights concerns (`rights_review_status` not in blocked set),
- have `staging_status == 'downloaded'`,
- exist locally within project root with matching SHA-256 and image signature.

Deduplicates duplicate provider IDs (e.g. Pixabay 5227800) into a single
`visual_items` record combining categories and tags. Always leaves
`publication_status = 'not_published'` on new imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Optional

from app.infrastructure.db.visual_catalogue_sql import VisualCatalogueSQLRepository
from app.infrastructure.external.local_visual_asset_storage import (
    VisualAssetStorageError,
    _signature_content_type,
)
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
)

_APPROVED_SEED_TYPE = "local_validation_only_approved_pixabay_records"
_BLOCKED_RIGHTS_STATUSES = frozenset(
    {"needs_rights_check", "rights_check_required", "rejected"}
)
_SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")


@dataclass(frozen=True)
class ExcludedVisualRecord:
    provider: str
    provider_asset_id: str
    category: Optional[str]
    reason: str


@dataclass
class VisualImportReport:
    """Summary of a controlled visual import run (contains zero secrets/paths)."""

    dry_run: bool
    imported_count: int = 0
    already_existed_in_storage_count: int = 0
    imported_asset_ids: list[str] = field(default_factory=list)
    excluded: list[ExcludedVisualRecord] = field(default_factory=list)


def _parse_reviewed_at(raw: Any) -> Optional[datetime]:
    if not isinstance(raw, str) or not raw.strip():
        return None
    val = raw.strip()
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _derive_title(provider: str, provider_asset_id: str, tags: list[str], categories: list[str]) -> str:
    if tags:
        lead = ", ".join(tags[:3]).title()
        return f"{lead} ({provider.title()} #{provider_asset_id})"
    cat = categories[0].title() if categories else "Visual"
    return f"{cat} reference ({provider.title()} #{provider_asset_id})"


class VisualCatalogueImporter:
    """Validates, uploads, verifies, and persists approved visual assets."""

    def __init__(
        self,
        *,
        repository: VisualCatalogueSQLRepository,
        storage: ProductionVisualAssetStorage,
        project_root: Optional[Path] = None,
        seed_path: Optional[Path] = None,
        staging_manifest_path: Optional[Path] = None,
    ) -> None:
        root = (
            Path(project_root)
            if project_root is not None
            else Path(__file__).resolve().parents[3]
        ).resolve()
        self._project_root = root
        self._repository = repository
        self._storage = storage
        self._seed_path = (
            Path(seed_path)
            if seed_path is not None
            else root / "docs/validation/pixabay_approved_seed.json"
        )
        self._staging_manifest_path = (
            Path(staging_manifest_path)
            if staging_manifest_path is not None
            else root / "docs/validation/pixabay_staging_assets.json"
        )

    def _resolve_local_file(self, raw_path: Any) -> Optional[Path]:
        if not isinstance(raw_path, str) or not raw_path.strip():
            return None
        candidate = Path(raw_path)
        if not candidate.is_absolute():
            candidate = self._project_root / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self._project_root)
        except ValueError:
            return None
        return resolved if resolved.is_file() else None

    async def run(self, *, dry_run: bool = False) -> VisualImportReport:
        report = VisualImportReport(dry_run=dry_run)
        seed = json.loads(self._seed_path.read_text(encoding="utf-8"))
        staging = json.loads(self._staging_manifest_path.read_text(encoding="utf-8"))
        if seed.get("seed_type") != _APPROVED_SEED_TYPE:
            return report

        staged_by_key: dict[tuple[str, str], dict[str, Any]] = {
            (str(row.get("pixabay_id", "")), str(row.get("category", ""))): row
            for row in staging.get("records", [])
        }

        # Group approved, eligible records by (provider, provider_asset_id) to deduplicate.
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        for row in seed.get("records", []):
            provider = str(row.get("provider", seed.get("provider", ""))).strip().lower()
            asset_id = str(row.get("pixabay_id", "")).strip()
            category = str(row.get("category", "")).strip().lower() or None

            if not provider or not asset_id or not category:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "missing_identity_or_category")
                )
                continue

            decision = row.get("reviewer_decision")
            if decision is None:
                decision = "approved" if row.get("approval_basis") == "manual_review" else None
            if decision != "approved":
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, f"review_not_approved:{decision or 'undecided'}")
                )
                continue

            rights_status = str(row.get("rights_review_status", "")).strip().lower()
            if not rights_status or rights_status in _BLOCKED_RIGHTS_STATUSES:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, f"rights_status_blocked:{rights_status or 'missing'}")
                )
                continue

            staged = staged_by_key.get((asset_id, category))
            if not staged or staged.get("staging_status") != "downloaded":
                reason = (
                    staged.get("failure_reason") or staged.get("staging_status")
                    if staged
                    else "not_in_staging_manifest"
                )
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, f"staging_unavailable:{reason}")
                )
                continue

            checksum = str(staged.get("checksum_sha256", "")).strip().lower()
            if not _SHA256.fullmatch(checksum):
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "invalid_checksum_format")
                )
                continue

            local_path = self._resolve_local_file(staged.get("local_staging_path"))
            if local_path is None:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "staged_file_missing")
                )
                continue

            data = local_path.read_bytes()
            actual_checksum = hashlib.sha256(data).hexdigest()
            if actual_checksum != checksum:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "checksum_mismatch")
                )
                continue

            content_type = str(staged.get("content_type", "")).strip().lower()
            if _signature_content_type(data) != content_type:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "image_signature_mismatch")
                )
                continue

            license_meta = row.get("license_metadata") or {}
            creator = str(row.get("creator", "")).strip()
            source_page_url = str(row.get("source_page_url", "")).strip()
            license_label = str(license_meta.get("license_label", "")).strip()
            license_source_url = str(license_meta.get("license_source_url", "")).strip()
            quality_score = row.get("quality_score")

            if (
                not creator
                or not source_page_url
                or not license_label
                or not license_source_url
                or not isinstance(quality_score, int)
            ):
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, category, "incomplete_metadata")
                )
                continue

            tags = [
                str(t).strip()
                for t in (row.get("tags") or [])
                if str(t).strip()
            ]
            key = (provider, asset_id)
            if key not in merged:
                merged[key] = {
                    "provider": provider,
                    "provider_asset_id": asset_id,
                    "categories": [category],
                    "tags": list(dict.fromkeys(tags)),
                    "creator": creator,
                    "quality_score": quality_score,
                    "source_page_url": source_page_url,
                    "license_label": license_label,
                    "license_source_url": license_source_url,
                    "rights_status": rights_status,
                    "rights_notes": row.get("rights_review_notes"),
                    "reviewed_at": _parse_reviewed_at(row.get("reviewed_at")),
                    "local_path": local_path,
                    "content_type": content_type,
                    "checksum_sha256": actual_checksum,
                    "byte_size": len(data),
                }
            else:
                entry = merged[key]
                if entry["checksum_sha256"] != actual_checksum:
                    report.excluded.append(
                        ExcludedVisualRecord(provider, asset_id, category, "duplicate_asset_checksum_conflict")
                    )
                    continue
                if category not in entry["categories"]:
                    entry["categories"].append(category)
                entry["tags"] = list(dict.fromkeys([*entry["tags"], *tags]))
                entry["quality_score"] = max(entry["quality_score"], quality_score)

        for entry in merged.values():
            provider = entry["provider"]
            asset_id = entry["provider_asset_id"]
            if dry_run:
                report.imported_count += 1
                report.imported_asset_ids.append(f"{provider}:{asset_id}")
                continue

            try:
                uploaded = await self._storage.upload_file(
                    provider=provider,
                    provider_asset_id=asset_id,
                    source_path=entry["local_path"],
                    content_type=entry["content_type"],
                    expected_checksum_sha256=entry["checksum_sha256"],
                )
            except VisualAssetStorageError as exc:
                report.excluded.append(
                    ExcludedVisualRecord(provider, asset_id, entry["categories"][0], f"storage_error:{exc}")
                )
                continue

            title = _derive_title(provider, asset_id, entry["tags"], entry["categories"])
            attribution = (
                f"Photo by {entry['creator']} via {provider.title()} "
                f"({entry['license_label']})"
            )
            self._repository.upsert_imported(
                provider=provider,
                provider_asset_id=asset_id,
                title=title,
                categories=entry["categories"],
                tags=entry["tags"],
                creator=entry["creator"],
                quality_score=entry["quality_score"],
                review_status="approved",
                object_key=uploaded.object_key,
                thumbnail_key=uploaded.thumbnail_key,
                content_type=uploaded.content_type,
                byte_size=uploaded.byte_size,
                checksum_sha256=uploaded.checksum_sha256,
                storage_status="available",
                source_page_url=entry["source_page_url"],
                license_label=entry["license_label"],
                license_source_url=entry["license_source_url"],
                attribution_text=attribution,
                rights_status=entry["rights_status"],
                rights_notes=entry["rights_notes"],
                reviewed_at=entry["reviewed_at"],
            )
            report.imported_count += 1
            if uploaded.already_existed:
                report.already_existed_in_storage_count += 1
            report.imported_asset_ids.append(f"{provider}:{asset_id}")

        return report
