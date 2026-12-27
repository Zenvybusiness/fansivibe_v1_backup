from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from app.infrastructure.external.visual_catalogue_repository import (
    VisualCatalogueRepository,
)


PNG = b"\x89PNG\r\n\x1a\nlocal-test-image"


def _row(asset_id="10", category="hair", **overrides):
    row = {
        "pixabay_id": asset_id,
        "category": category,
        "provider": "pixabay",
        "creator": "creator",
        "source_page_url": f"https://pixabay.com/photos/item-{asset_id}/",
        "license_metadata": {
            "license_label": "Pixabay Content License",
            "license_source_url": "https://pixabay.com/service/license-summary/",
        },
        "quality_score": 4,
        "approval_basis": "manual_review",
    }
    row.update(overrides)
    return row


def _fixture_repo(tmp_path: Path, rows, *, missing=False, bad_checksum=False):
    root = tmp_path
    seed_path = root / "docs/validation/pixabay_approved_seed.json"
    manifest_path = root / "docs/validation/pixabay_staging_assets.json"
    seed_path.parent.mkdir(parents=True)
    seed_path.write_text(
        json.dumps(
            {
                "seed_type": "local_validation_only_approved_pixabay_records",
                "provider": "pixabay",
                "records": rows,
            }
        ),
        encoding="utf-8",
    )
    staging_rows = []
    for row in rows:
        relative = Path("backend/.tmp/pixabay_staging/visual_assets") / "pixabay" / f"{row['pixabay_id']}.png"
        local_path = root / relative
        if not missing:
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_bytes(PNG)
        checksum = hashlib.sha256(PNG).hexdigest()
        if bad_checksum:
            checksum = "0" * 64
        staging_rows.append(
            {
                "pixabay_id": row["pixabay_id"],
                "category": row["category"],
                "staging_status": "downloaded",
                "local_staging_path": relative.as_posix(),
                "checksum_sha256": checksum,
            }
        )
    manifest_path.write_text(json.dumps({"records": staging_rows}), encoding="utf-8")
    return VisualCatalogueRepository(
        seed_path,
        manifest_path,
        project_root=root,
    )


def test_loads_approved_staged_records_from_validation_artifacts():
    root = Path(__file__).resolve().parents[2]
    repo = VisualCatalogueRepository(project_root=root)

    records = repo.load()

    assert repo.validation_only is True
    assert len(records) == 6
    assert all(record.publication_status == "not_published" for record in records)
    assert all(not hasattr(record, "local_staging_path") for record in records)
    assert all(record.local_asset_ref.startswith("visual-asset://pixabay/") for record in records)


def test_excludes_failed_asset_id_10195877():
    root = Path(__file__).resolve().parents[2]
    records = VisualCatalogueRepository(project_root=root).load()

    assert "10195877" not in {record.asset_id for record in records}


@pytest.mark.parametrize(
    "decision",
    ["rights_check_required", "rejected", "undecided"],
)
def test_excludes_unapproved_seed_record(tmp_path, decision):
    repo = _fixture_repo(
        tmp_path,
        [_row(reviewer_decision=decision)],
    )

    assert repo.load() == []


def test_excludes_record_with_missing_local_file(tmp_path):
    repo = _fixture_repo(tmp_path, [_row()], missing=True)

    assert repo.load() == []


def test_excludes_record_with_checksum_mismatch(tmp_path):
    repo = _fixture_repo(tmp_path, [_row()], bad_checksum=True)

    assert repo.load() == []


def test_duplicate_asset_ids_merge_categories_into_one_record(tmp_path):
    repo = _fixture_repo(
        tmp_path,
        [_row(category="accessories"), _row(category="footwear")],
    )

    records = repo.load()

    assert len(records) == 1
    assert records[0].asset_id == "10"
    assert records[0].categories == ("accessories", "footwear")


def test_category_filter_matches_merged_categories(tmp_path):
    repo = _fixture_repo(
        tmp_path,
        [_row(category="accessories"), _row(category="footwear")],
    )

    records = repo.load(category="footwear")

    assert len(records) == 1
    assert records[0].asset_id == "10"


def test_empty_catalogue_result(tmp_path):
    repo = _fixture_repo(tmp_path, [])

    assert repo.load() == []
