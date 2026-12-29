"""VC-03 Host Acceptance Script: Read-Only Live R2 HTTP Auth & Full Process Restart.

- ZERO R2 writes, overwrites, or deletions.
- Reuses only the two existing authorized objects in `fansivibe-media-dev`:
  - visuals/vc03_acceptance_test/vc03-r2-4ed1974424/original.png (157 B)
  - visuals/vc03_acceptance_test/vc03-r2-4ed1974424/thumbnail.webp (66 B)
- Starts two sequential isolated uvicorn processes on 127.0.0.1:18083 and verifies
  distinct PIDs, exact checksums, draft/unpublish/archive denial, and clean shutdown.
- Fails closed on wrong DB identity or wrong R2 bucket. Never prints secrets or signed URLs.

Usage on Ubuntu host:
  set -a && source "$HOME/.config/fansivibe/vc03-test.env" && set +a
  export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
  cd backend && .venv/bin/python scripts/vc03_live_r2_http_acceptance.py
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import os
import subprocess
import sys
import time
from uuid import uuid4

import httpx
from sqlalchemy import create_engine, delete

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

from app.config.settings import get_settings
from app.infrastructure.db.models import (
    CatalogueAuditEvent,
    CatalogueEntry,
    CatalogueRevision,
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)
from sqlalchemy.orm import sessionmaker
from tests.db_safety import verify_isolated_test_target

EXPECTED_BUCKET = "fansivibe-media-dev"
ORIG_KEY = "visuals/vc03_acceptance_test/vc03-r2-4ed1974424/original.png"
THUMB_KEY = "visuals/vc03_acceptance_test/vc03-r2-4ed1974424/thumbnail.webp"
ORIG_SIZE = 157
ORIG_SHA = "158c3fe949fd94b5f18406ce2616b1967710298152c9f5c6c64355e78d51aed9"
THUMB_SIZE = 66
THUMB_SHA = "a727f25eb664533ccdb62c31ad1f2ca47108717479baffb571755ecb69ae912d"
PORT = 18083
BASE_URL = f"http://127.0.0.1:{PORT}"


def _wait_ready(timeout_s: float = 20.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            r = httpx.get(f"{BASE_URL}/v1/catalogue", timeout=2.0)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError("Isolated uvicorn backend did not become ready in time.")


def _start_backend(env: dict[str, str]) -> subprocess.Popen:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
        ],
        cwd=BACKEND_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    _wait_ready()
    return proc


def _stop_backend(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def main() -> int:
    test_db_url = os.environ.get("FANSIVIBE_TEST_DATABASE_URL", "")
    os.environ["DATABASE_URL"] = test_db_url
    verify_isolated_test_target(test_db_url, verify_app_session=False)

    get_settings.cache_clear()
    settings = get_settings()
    if settings.media_storage_provider != "r2":
        raise RuntimeError(f"Expected MEDIA_STORAGE_PROVIDER=r2, got {settings.media_storage_provider!r}")
    if settings.r2_bucket_name != EXPECTED_BUCKET:
        raise RuntimeError(f"Expected R2_BUCKET_NAME={EXPECTED_BUCKET}, got {settings.r2_bucket_name!r}")

    engine = create_engine(test_db_url)
    Session = sessionmaker(bind=engine)
    now = datetime.now(timezone.utc)
    entry_id = uuid4()
    vi_id = uuid4()
    asset_id = uuid4()
    prov_id = uuid4()
    code = f"R2ACC-{uuid4().hex[:6].upper()}"

    # Seed isolated DB metadata pointing to existing authorized R2 objects (zero R2 writes)
    with Session() as db:
        db.add(
            CatalogueEntry(
                id=entry_id,
                collection_code=code,
                content_family="B",
                primary_category="Hairstyles",
                primary_subcategory="Short",
                title="VC03 Read-Only R2 Acceptance Fixture",
                short_description="Synthetic metadata referencing existing R2 objects.",
                review_status="pending_review",
                publication_status="not_published",
                created_by="vc03_acceptance",
                updated_by="vc03_acceptance",
                created_at=now,
                updated_at=now,
            )
        )
        db.flush()
        db.add(
            VisualItem(
                id=vi_id,
                provider="vc03_acceptance_test",
                provider_asset_id=f"ro-{uuid4().hex[:8]}",
                title="VC03 Read-Only R2 Fixture",
                categories=["hair"],
                tags=["acceptance"],
                creator="founder",
                quality_score=80,
                review_status="approved",
                publication_status="not_published",
                created_at=now,
                updated_at=now,
            )
        )
        db.flush()
        db.add(
            VisualAssetRow(
                id=asset_id,
                visual_item_id=vi_id,
                catalogue_entry_id=entry_id,
                asset_role="primary",
                sort_order=0,
                object_key=ORIG_KEY,
                thumbnail_key=THUMB_KEY,
                content_type="image/png",
                byte_size=ORIG_SIZE,
                checksum_sha256=ORIG_SHA,
                storage_status="available",
                created_at=now,
                updated_at=now,
            )
        )
        db.add(
            VisualProvenance(
                id=prov_id,
                visual_item_id=vi_id,
                source_page_url="https://example.invalid/vc03-acceptance",
                provider="vc03_acceptance_test",
                license_label="Synthetic Test Only",
                license_source_url="https://example.invalid/license",
                attribution_text="Synthetic VC-03 acceptance object",
                rights_status="approved_for_public",
                reviewed_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

    proc1 = proc2 = None
    op_key = os.environ.get("FANSIVIBE_OPERATOR_API_KEY") or f"vc03-ephemeral-op-{uuid4().hex}"
    child_env = {**os.environ, "DATABASE_URL": test_db_url, "FANSIVIBE_OPERATOR_API_KEY": op_key, "MEDIA_STORAGE_PROVIDER": "r2"}
    op_headers = {"X-Operator-Key": op_key}

    try:
        # Process #1: Draft denied -> Publish -> Retrieve & verify checksums
        proc1 = _start_backend(child_env)
        pid1 = proc1.pid
        assert httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content").status_code == 404, "Draft media leaked!"

        with Session() as db:
            e = db.get(CatalogueEntry, entry_id)
            e.review_status = "approved"
            e.publication_status = "published"
            e.published_at = now
            db.commit()

        r_orig = httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content?variant=original", timeout=15)
        r_thumb = httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content?variant=thumbnail", timeout=15)
        assert r_orig.status_code == 200 and len(r_orig.content) == ORIG_SIZE
        assert hashlib.sha256(r_orig.content).hexdigest() == ORIG_SHA
        assert r_thumb.status_code == 200 and len(r_thumb.content) == THUMB_SIZE
        assert hashlib.sha256(r_thumb.content).hexdigest() == THUMB_SHA
        _stop_backend(proc1)
        proc1 = None

        # Process #2: Full restart with distinct PID -> retrieve again & verify checksums
        proc2 = _start_backend(child_env)
        pid2 = proc2.pid
        assert pid2 != pid1, "Process PID did not change on restart!"

        r_orig2 = httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content?variant=original", timeout=15)
        r_thumb2 = httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content?variant=thumbnail", timeout=15)
        assert r_orig2.status_code == 200 and hashlib.sha256(r_orig2.content).hexdigest() == ORIG_SHA
        assert r_thumb2.status_code == 200 and hashlib.sha256(r_thumb2.content).hexdigest() == THUMB_SHA

        # Unpublish & archive immediately deny public access
        assert httpx.post(f"{BASE_URL}/v1/admin/catalogue/entries/{entry_id}/unpublish", headers=op_headers, json={"reason": "acc"}).status_code == 200
        assert httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content").status_code == 404
        assert httpx.post(f"{BASE_URL}/v1/admin/catalogue/entries/{entry_id}/archive", headers=op_headers, json={"reason": "acc"}).status_code == 200
        assert httpx.get(f"{BASE_URL}/v1/catalogue/media/{asset_id}/content").status_code == 404

        print(f"VC03 LIVE R2 HTTP + RESTART ACCEPTANCE: PASSED")
        print(f"  bucket={EXPECTED_BUCKET}")
        print(f"  pid_before={pid1} pid_after={pid2} distinct_pid=True")
        print(f"  orig_verified={ORIG_KEY} ({ORIG_SIZE} B, sha256_match=True)")
        print(f"  thumb_verified={THUMB_KEY} ({THUMB_SIZE} B, sha256_match=True)")
        print("  draft_denied=True published_ok=True unpublish_denied=True archive_denied=True")
        return 0
    finally:
        _stop_backend(proc1)
        _stop_backend(proc2)
        with Session() as db:
            db.execute(delete(CatalogueAuditEvent).where(CatalogueAuditEvent.target_id == str(entry_id)))
            db.execute(delete(CatalogueRevision).where(CatalogueRevision.entry_id == entry_id))
            db.execute(delete(VisualProvenance).where(VisualProvenance.id == prov_id))
            db.execute(delete(VisualAssetRow).where(VisualAssetRow.id == asset_id))
            db.execute(delete(VisualItem).where(VisualItem.id == vi_id))
            db.execute(delete(CatalogueEntry).where(CatalogueEntry.id == entry_id))
            db.commit()
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
