"""Read-only validation catalogue built from local Pixabay validation artifacts."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import ClassVar


_APPROVED_SEED_TYPE = "local_validation_only_approved_pixabay_records"
_SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")
_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
}


@dataclass(frozen=True)
class VisualCatalogueRecord:
    asset_id: str
    category: str
    categories: tuple[str, ...]
    source_provider: str
    creator: str
    source_page_url: str
    license_metadata: dict[str, str]
    local_asset_ref: str
    quality_score: int
    publication_status: str = "not_published"


class VisualCatalogueRepository:
    """Load checksum-verified records for local validation only."""

    validation_only: ClassVar[bool] = True

    def __init__(
        self,
        seed_path: Path | None = None,
        staging_manifest_path: Path | None = None,
        *,
        project_root: Path | None = None,
    ) -> None:
        root = (
            Path(project_root)
            if project_root is not None
            else Path(__file__).resolve().parents[4]
        ).resolve()
        self._project_root = root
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

    def load(self, *, category: str | None = None) -> list[VisualCatalogueRecord]:
        seed = json.loads(self._seed_path.read_text(encoding="utf-8"))
        staging = json.loads(self._staging_manifest_path.read_text(encoding="utf-8"))
        if seed.get("seed_type") != _APPROVED_SEED_TYPE:
            return []

        staged_by_key = {
            (str(row.get("pixabay_id")), row.get("category")): row
            for row in staging.get("records", [])
        }
        records: dict[tuple[str, str], VisualCatalogueRecord] = {}
        for row in seed.get("records", []):
            decision = row.get("reviewer_decision")
            if decision is None:
                # The seed is prefiltered; its manual-review basis supplies the omitted decision.
                decision = "approved" if row.get("approval_basis") == "manual_review" else None
            if decision != "approved" or row.get("rights_review_status") in {
                "needs_rights_check",
                "rights_check_required",
            }:
                continue

            asset_id = str(row.get("pixabay_id", ""))
            row_category = row.get("category")
            staged = staged_by_key.get((asset_id, row_category))
            if (
                not asset_id
                or not isinstance(row_category, str)
                or not staged
                or staged.get("staging_status") != "downloaded"
            ):
                continue
            checksum = staged.get("checksum_sha256", "")
            if not _SHA256.fullmatch(checksum):
                continue
            provider = str(row.get("provider", seed.get("provider", "")))
            local_path = self._resolve_asset_path(asset_id, provider, staged)
            if local_path is None or not local_path.is_file():
                continue
            try:
                file_checksum = hashlib.sha256(local_path.read_bytes()).hexdigest()
            except OSError:
                continue
            if file_checksum != checksum.lower():
                continue

            license_metadata = row.get("license_metadata")
            creator = row.get("creator")
            source_page_url = row.get("source_page_url")
            quality_score = row.get("quality_score")
            if (
                not provider
                or not isinstance(creator, str)
                or not creator
                or not isinstance(source_page_url, str)
                or not source_page_url
                or not isinstance(license_metadata, dict)
                or not license_metadata.get("license_label")
                or not license_metadata.get("license_source_url")
                or not isinstance(quality_score, int)
            ):
                continue
            key = (provider, asset_id)
            existing = records.get(key)
            if existing:
                if (
                    existing.source_page_url != source_page_url
                    or existing.creator != creator
                    or existing.license_metadata != license_metadata
                    or existing.quality_score != quality_score
                ):
                    continue
                categories = tuple(dict.fromkeys((*existing.categories, row_category)))
                records[key] = replace(existing, categories=categories)
                continue

            records[key] = VisualCatalogueRecord(
                asset_id=asset_id,
                category=row_category,
                categories=(row_category,),
                source_provider=provider,
                creator=creator,
                source_page_url=source_page_url,
                license_metadata=dict(license_metadata),
                local_asset_ref=f"visual-asset://{provider}/{asset_id}",
                quality_score=quality_score,
            )

        result = list(records.values())
        return [record for record in result if category in record.categories] if category else result

    def _resolve_asset_path(
        self, asset_id: str, provider: str, staged: dict[str, object]
    ) -> Path | None:
        content_type = staged.get("content_type")
        extension = _EXTENSIONS.get(str(content_type))
        if extension:
            stored_path = (
                self._project_root
                / "backend/.tmp/pixabay_staging/visual_assets"
                / provider
                / f"{asset_id}.{extension}"
            )
            stored_path = stored_path.resolve()
            try:
                stored_path.relative_to(self._project_root)
            except ValueError:
                return None
            if stored_path.exists():
                return stored_path
        return self._resolve_staged_path(staged.get("local_staging_path"))

    def _resolve_staged_path(self, value: object) -> Path | None:
        if not isinstance(value, str) or not value:
            return None
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = self._project_root / candidate
        candidate = candidate.resolve()
        try:
            candidate.relative_to(self._project_root)
        except ValueError:
            return None
        return candidate
