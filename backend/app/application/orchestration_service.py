"""AFC-10.1 — Persistent PostgreSQL-backed Acquisition Campaign & Job Orchestration (DEC-085).

Reuses `acquisition_campaigns` and `acquisition_jobs` with atomic `FOR UPDATE SKIP LOCKED`
worker claiming, lease-token fencing, bounded retries, pause/resume/cancel, and strict
Mode 2 default (`mode_3` auto-publish remains prohibited).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.infrastructure.db.models import AcquisitionCampaign, AcquisitionJob

_PERMANENT_ERROR_CODES = frozenset({
    "MISSING_VISUAL_RIGHTS",
    "SOURCE_NOT_AUTHORIZED",
    "SOURCE_TAKEDOWN_REQUIRED",
    "ASIN_MISMATCH",
    "VARIANT_MISMATCH",
    "TAG_MISMATCH",
    "HARD_IDENTITY_CONFLICT",
    "AD_SPACE_NOT_AUTHORIZED",
})


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_campaign(c: AcquisitionCampaign, job_counts: Optional[dict[str, int]] = None) -> dict[str, Any]:
    return {
        "id": str(c.id),
        "campaign_code": c.campaign_code,
        "status": c.status,
        "content_family": c.content_family,
        "primary_category": c.primary_category,
        "primary_subcategory": c.primary_subcategory,
        "target_quantity": c.target_quantity,
        "budget_min": float(c.budget_min) if c.budget_min is not None else None,
        "budget_max": float(c.budget_max) if c.budget_max is not None else None,
        "source_id": c.source_id,
        "source_authorization_ref": c.source_authorization_ref,
        "automation_mode": c.automation_mode,
        "priority": c.priority,
        "created_by": c.created_by,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        "job_counts": job_counts or {},
    }


def serialize_job(j: AcquisitionJob) -> dict[str, Any]:
    return {
        "id": str(j.id),
        "campaign_id": str(j.campaign_id),
        "idempotency_key": j.idempotency_key,
        "source_id": j.source_id,
        "source_product_id": j.source_product_id,
        "status": j.status,
        "checkpoint_stage": j.checkpoint_stage,
        "attempt_count": j.attempt_count,
        "max_attempts": j.max_attempts,
        "next_retry_at": j.next_retry_at.isoformat() if j.next_retry_at else None,
        "is_permanent_failure": j.is_permanent_failure,
        "last_error_code": j.last_error_code,
        "last_error_summary": j.last_error_summary,
        "lease_owner": j.lease_owner,
        "lease_expires_at": j.lease_expires_at.isoformat() if j.lease_expires_at else None,
        "catalogue_entry_id": str(j.catalogue_entry_id) if j.catalogue_entry_id else None,
        "updated_at": j.updated_at.isoformat() if j.updated_at else None,
    }


def create_campaign(
    db: Session,
    *,
    campaign_code: str,
    primary_category: str,
    target_quantity: int,
    source_id: str,
    actor_id: str,
    primary_subcategory: Optional[str] = None,
    content_family: str = "A",
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
    source_authorization_ref: Optional[str] = None,
    automation_mode: str = "mode_2",
    constraints: Optional[dict[str, Any]] = None,
    priority: int = 100,
) -> AcquisitionCampaign:
    if automation_mode not in ("mode_1", "mode_2"):
        raise ValueError("Only mode_1 and mode_2 are permitted (mode_3 auto-publish is disabled).")
    if target_quantity <= 0:
        raise ValueError("target_quantity must be positive.")
    # Scope correction (2026-12-31): Wikimedia collection is paused and isolated;
    # active AFC campaigns target Amazon India men's fashion (Clothing, Sneakers, Accessories).
    if source_id == "wikimedia_commons":
        initial_status = "paused"
    elif source_id == "amazon_in_assisted" or bool((source_authorization_ref or "").strip()):
        initial_status = "queued"
    else:
        initial_status = "awaiting_source_authorization"
    now = _utc_now()
    c = AcquisitionCampaign(
        id=uuid4(),
        campaign_code=campaign_code.strip().upper(),
        status=initial_status,
        content_family=content_family.strip().upper(),
        primary_category=primary_category.strip(),
        primary_subcategory=primary_subcategory.strip() if primary_subcategory else None,
        target_quantity=int(target_quantity),
        budget_min=Decimal(str(budget_min)) if budget_min is not None else None,
        budget_max=Decimal(str(budget_max)) if budget_max is not None else None,
        source_id=source_id.strip(),
        source_authorization_ref=source_authorization_ref.strip() if source_authorization_ref else None,
        automation_mode=automation_mode,
        constraints_json=dict(constraints or {}),
        priority=int(priority),
        created_by=actor_id,
        created_at=now,
        updated_at=now,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def enqueue_job(
    db: Session,
    *,
    campaign_id: UUID,
    idempotency_key: str,
    source_id: str,
    source_product_id: Optional[str] = None,
    payload: Optional[dict[str, Any]] = None,
    max_attempts: int = 3,
) -> tuple[AcquisitionJob, bool]:
    """Idempotent job enqueue — returns `(job, created)`."""
    existing = db.execute(
        select(AcquisitionJob).where(AcquisitionJob.idempotency_key == idempotency_key)
    ).scalar_one_or_none()
    if existing is not None:
        return existing, False
    campaign = db.get(AcquisitionCampaign, campaign_id)
    if campaign is None:
        raise LookupError("Campaign not found.")
    initial_status = (
        "awaiting_source_authorization"
        if campaign.status == "awaiting_source_authorization"
        else "queued"
    )
    now = _utc_now()
    j = AcquisitionJob(
        id=uuid4(),
        campaign_id=campaign.id,
        idempotency_key=idempotency_key.strip(),
        source_id=source_id.strip(),
        source_product_id=source_product_id.strip() if source_product_id else None,
        status=initial_status,
        checkpoint_stage="planned",
        attempt_count=0,
        max_attempts=max(1, int(max_attempts)),
        payload_json=dict(payload or {}),
        created_at=now,
        updated_at=now,
    )
    db.add(j)
    db.commit()
    db.refresh(j)
    return j, True


def claim_next_job(
    db: Session,
    *,
    worker_id: str,
    lease_seconds: int = 60,
) -> Optional[AcquisitionJob]:
    """Atomically claim one eligible job or recover an expired lease (`FOR UPDATE SKIP LOCKED`)."""
    now = _utc_now()
    stmt = (
        select(AcquisitionJob)
        .join(AcquisitionCampaign, AcquisitionCampaign.id == AcquisitionJob.campaign_id)
        .where(
            AcquisitionCampaign.status.notin_(("paused", "cancelled", "blocked", "awaiting_source_authorization")),
            or_(
                AcquisitionJob.status == "queued",
                and_(
                    AcquisitionJob.status == "retry_scheduled",
                    or_(AcquisitionJob.next_retry_at.is_(None), AcquisitionJob.next_retry_at <= now),
                ),
                and_(
                    AcquisitionJob.status == "running",
                    AcquisitionJob.lease_expires_at.is_not(None),
                    AcquisitionJob.lease_expires_at < now,
                ),
            ),
        )
        .order_by(AcquisitionCampaign.priority.asc(), AcquisitionJob.created_at.asc())
        .with_for_update(of=AcquisitionJob, skip_locked=True)
        .limit(1)
    )
    job = db.execute(stmt).scalar_one_or_none()
    if job is None:
        return None
    job.status = "running"
    job.lease_owner = worker_id
    job.lease_token = uuid4()
    job.lease_expires_at = now + timedelta(seconds=max(5, int(lease_seconds)))
    job.attempt_count += 1
    job.updated_at = now
    db.commit()
    db.refresh(job)
    return job


def advance_job_checkpoint(
    db: Session,
    *,
    job_id: UUID,
    lease_token: UUID,
    checkpoint_stage: str,
    next_status: str = "running",
    catalogue_entry_id: Optional[UUID] = None,
) -> AcquisitionJob:
    """Fenced checkpoint update — rejects stale/expired workers or cancelled jobs."""
    job = db.execute(
        select(AcquisitionJob)
        .where(AcquisitionJob.id == job_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if job is None:
        raise LookupError("Job not found.")
    if job.status in ("cancelled", "paused"):
        raise PermissionError(f"Job is {job.status}; cannot commit checkpoint.")
    if job.lease_token != lease_token:
        raise PermissionError("Stale worker lease token; commit rejected.")
    now = _utc_now()
    job.checkpoint_stage = checkpoint_stage
    job.status = next_status
    if catalogue_entry_id is not None:
        job.catalogue_entry_id = catalogue_entry_id
    if next_status in ("completed", "awaiting_founder_review", "blocked", "failed"):
        job.lease_owner = None
        job.lease_token = None
        job.lease_expires_at = None
    job.updated_at = now
    db.commit()
    db.refresh(job)
    return job


def fail_job(
    db: Session,
    *,
    job_id: UUID,
    lease_token: UUID,
    error_code: str,
    error_summary: str,
    permanent: bool = False,
    retry_delay_seconds: int = 30,
) -> AcquisitionJob:
    """Record job failure: bounded retry for transient errors; immediate `blocked` for compliance errors."""
    job = db.execute(
        select(AcquisitionJob)
        .where(AcquisitionJob.id == job_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if job is None:
        raise LookupError("Job not found.")
    if job.lease_token != lease_token:
        raise PermissionError("Stale worker lease token; failure update rejected.")
    is_perm = permanent or (error_code in _PERMANENT_ERROR_CODES)
    now = _utc_now()
    job.last_error_code = error_code
    job.last_error_summary = (error_summary or "")[:2000]
    job.is_permanent_failure = is_perm
    job.lease_owner = None
    job.lease_token = None
    job.lease_expires_at = None
    if is_perm:
        job.status = "blocked"
        job.next_retry_at = None
    elif job.attempt_count < job.max_attempts:
        job.status = "retry_scheduled"
        job.next_retry_at = now + timedelta(seconds=max(1, int(retry_delay_seconds)))
    else:
        job.status = "failed"
        job.next_retry_at = None
    job.updated_at = now
    db.commit()
    db.refresh(job)
    return job


def pause_campaign(db: Session, *, campaign_id: UUID) -> AcquisitionCampaign:
    c = db.get(AcquisitionCampaign, campaign_id)
    if c is None:
        raise LookupError("Campaign not found.")
    c.status = "paused"
    c.updated_at = _utc_now()
    db.commit()
    db.refresh(c)
    return c


def resume_campaign(db: Session, *, campaign_id: UUID) -> AcquisitionCampaign:
    c = db.get(AcquisitionCampaign, campaign_id)
    if c is None:
        raise LookupError("Campaign not found.")
    if c.status == "cancelled":
        raise ValueError("Cannot resume a cancelled campaign.")
    c.status = "queued"
    c.updated_at = _utc_now()
    db.commit()
    db.refresh(c)
    return c


def cancel_job(db: Session, *, job_id: UUID) -> AcquisitionJob:
    j = db.get(AcquisitionJob, job_id)
    if j is None:
        raise LookupError("Job not found.")
    j.status = "cancelled"
    j.lease_owner = None
    j.lease_token = None
    j.lease_expires_at = None
    j.updated_at = _utc_now()
    db.commit()
    db.refresh(j)
    return j


def retry_job(db: Session, *, job_id: UUID) -> AcquisitionJob:
    j = db.get(AcquisitionJob, job_id)
    if j is None:
        raise LookupError("Job not found.")
    if j.is_permanent_failure or j.status == "blocked":
        raise ValueError("Permanent compliance failure cannot be retried.")
    j.status = "queued"
    j.next_retry_at = None
    j.updated_at = _utc_now()
    db.commit()
    db.refresh(j)
    return j


def list_campaigns_with_counts(db: Session) -> list[dict[str, Any]]:
    campaigns = db.execute(
        select(AcquisitionCampaign).order_by(AcquisitionCampaign.created_at.desc())
    ).scalars().all()
    out: list[dict[str, Any]] = []
    for c in campaigns:
        jobs = db.execute(
            select(AcquisitionJob).where(AcquisitionJob.campaign_id == c.id)
        ).scalars().all()
        counts: dict[str, int] = {}
        for j in jobs:
            counts[j.status] = counts.get(j.status, 0) + 1
        out.append(serialize_campaign(c, counts))
    return out


def renew_job_lease(
    db: Session,
    *,
    job_id: UUID,
    lease_token: UUID,
    lease_seconds: int = 60,
) -> AcquisitionJob:
    """Renew an active worker lease atomically; rejects stale tokens or cancelled jobs."""
    job = db.execute(
        select(AcquisitionJob)
        .where(AcquisitionJob.id == job_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if job is None:
        raise LookupError("Job not found.")
    if job.status in ("cancelled", "paused") or job.lease_token != lease_token:
        raise PermissionError("Cannot renew stale, paused, or cancelled job lease.")
    now = _utc_now()
    job.lease_expires_at = now + timedelta(seconds=max(5, int(lease_seconds)))
    job.updated_at = now
    db.commit()
    db.refresh(job)
    return job


def get_campaign_detail(db: Session, *, campaign_id: UUID) -> dict[str, Any]:
    c = db.get(AcquisitionCampaign, campaign_id)
    if c is None:
        raise LookupError("Campaign not found.")
    jobs = db.execute(
        select(AcquisitionJob)
        .where(AcquisitionJob.campaign_id == c.id)
        .order_by(AcquisitionJob.created_at.asc())
    ).scalars().all()
    counts: dict[str, int] = {}
    for j in jobs:
        counts[j.status] = counts.get(j.status, 0) + 1
    return {
        "campaign": serialize_campaign(c, counts),
        "jobs": [serialize_job(j) for j in jobs],
    }


import threading

_VISUAL_ASSESS_SEM = threading.Semaphore(1)


def assess_image_visual_relevance(
    raw_bytes: bytes,
    *,
    title: str,
    category: str,
    subcategory: str,
    host: str = "http://127.0.0.1:11434",
    model: str = "qwen3-vl:4b-instruct",
    timeout_s: float = 45.0,
) -> dict[str, Any]:
    """Bounded 1-concurrent local Ollama qwen3-vl:4b-instruct visual eligibility check.

    Note: Shares no global cross-process lock with interactive AI Stylist (`llm_backend.py`);
    uses a worker-local Semaphore(1) and defers cleanly when busy or unreachable.
    """
    import base64
    import json as _json
    import httpx

    if not _VISUAL_ASSESS_SEM.acquire(blocking=False):
        return {"status": "deferred_gpu_busy", "model": model}
    try:
        try:
            tags = httpx.get(f"{host.rstrip('/')}/api/tags", timeout=2.5)
            if tags.status_code != 200:
                return {"status": "deferred_gpu_unavailable", "model": model}
        except Exception:
            return {"status": "deferred_gpu_unavailable", "model": model}

        # Downscale only the in-memory copy sent to Ollama so huge originals do not trigger 400s.
        send_bytes = raw_bytes
        try:
            from io import BytesIO
            from PIL import Image

            with Image.open(BytesIO(raw_bytes)) as img:
                img = img.convert("RGB")
                img.thumbnail((1024, 1024))
                buf = BytesIO()
                img.save(buf, format="JPEG", quality=85)
                send_bytes = buf.getvalue()
        except Exception:
            pass

        b64 = base64.b64encode(send_bytes).decode("ascii")
        prompt = (
            f"You are a fashion catalogue inspector. Declared category: {category} / {subcategory}. "
            f"Title: {title[:100]}. Reply with one short JSON object: "
            '{"relevant": true/false, "category_accurate": true/false, "clarity": "good|fair|poor", "note": "<=15 words"}.'
        )
        resp = httpx.post(
            f"{host.rstrip('/')}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "images": [b64],
                "format": "json",
                "stream": False,
                "options": {"num_ctx": 4096, "num_predict": 200},
            },
            timeout=timeout_s,
        )
        resp.raise_for_status()
        text = (resp.json().get("response") or "").strip()
        parsed = _json.loads(text)
        rel = bool(parsed.get("relevant"))
        acc = bool(parsed.get("category_accurate"))
        if not rel:
            status = "rejected_irrelevant"
        elif not acc:
            status = "uncertain_needs_review"
        else:
            status = "passed"
        return {
            "status": status,
            "model": model,
            "relevant": rel,
            "category_accurate": acc,
            "clarity": str(parsed.get("clarity") or "unknown"),
            "note": str(parsed.get("note") or "")[:160],
        }
    except Exception as exc:
        return {"status": "assessment_error", "model": model, "error": str(exc)[:200]}
    finally:
        _VISUAL_ASSESS_SEM.release()


def _compute_image_fingerprint(raw: bytes) -> dict[str, Any]:
    """Validate image magic bytes, size cap (10 MB), dimensions, SHA-256, and 8x8 perceptual aHash."""
    import hashlib
    from io import BytesIO

    max_bytes = 10 * 1024 * 1024
    if not raw or len(raw) > max_bytes:
        raise ValueError(f"image_size_out_of_bounds:{len(raw)}")
    if raw[:3] == b"\xff\xd8\xff":
        detected_mime = "image/jpeg"
    elif raw[:8] == b"\x89PNG\r\n\x1a\n":
        detected_mime = "image/png"
    elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        detected_mime = "image/webp"
    else:
        raise ValueError("invalid_image_signature")

    sha256_hex = hashlib.sha256(raw).hexdigest()
    width: Optional[int] = None
    height: Optional[int] = None
    ahash: Optional[str] = None
    try:
        from PIL import Image

        with Image.open(BytesIO(raw)) as img:
            width, height = img.size
            if width <= 0 or height <= 0:
                raise ValueError("invalid_image_dimensions")
            tiny = img.convert("L").resize((8, 8))
            pixels = list(tiny.getdata())
            avg = sum(pixels) / len(pixels)
            bits = "".join("1" if p >= avg else "0" for p in pixels)
            ahash = f"{int(bits, 2):016x}"
    except ValueError:
        raise
    except Exception:
        # Pillow unavailable or corrupt header — leave dimensions None so caller can decide
        pass
    return {
        "mime_type": detected_mime,
        "byte_size": len(raw),
        "checksum_sha256": sha256_hex,
        "pixel_width": width,
        "pixel_height": height,
        "ahash": ahash,
    }


def _ahash_distance(h1: str, h2: str) -> int:
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except Exception:
        return 64


# Default canonical Wikimedia category mapping (founder never supplies individual URLs).
WIKIMEDIA_DEFAULT_SLOTS: dict[tuple[str, str], tuple[str, str]] = {
    ("Clothing", "Shirts"): ("Category:Dress shirts", "B"),
    ("Footwear", "Loafers"): ("Category:Loafers", "B"),
    ("Accessories", "Watches"): ("Category:Wristwatches", "B"),
    ("Complete outfits", "Office and interview"): ("Category:Men in suits", "C"),
    ("Complete outfits", "Smart casual"): ("Category:Men in suits", "C"),
    ("Hairstyles", "Short"): ("Category:Short hair", "B"),
    ("Beard and grooming", "Beard styles"): ("Category:Full beards", "B"),
    ("Appearance education and trends", "Practical styling guides"): ("Category:Plain weave", "D"),
}


def _execute_wikimedia_job(
    db: Session,
    *,
    job: AcquisitionJob,
    campaign: AcquisitionCampaign,
    worker_id: str,
    lease_token: UUID,
    http_get: Optional[Any] = None,
    visual_storage_dir: Optional[str] = None,
    visual_storage: Optional[Any] = None,
    download_images: bool = False,
    visual_assess_fn: Optional[Any] = None,
) -> dict[str, Any]:
    """AFC-12F — Execute a genuine Wikimedia Commons discovery job inside the persistent worker."""
    import os
    from pathlib import Path

    import httpx

    from app.application.catalogue_intelligence import enrich_product_fashion_intelligence
    from app.domain.catalogue_contract import valid_category_pairs
    from app.domain.services.wikimedia_reference_adapter import discover_wikimedia_category_references
    from app.infrastructure.db.models import CatalogueEntry, VisualAssetRow, VisualItem, VisualProvenance

    payload = dict(job.payload_json or {})
    prim_cat = str(payload.get("primary_category") or campaign.primary_category).strip()
    prim_sub = str(payload.get("primary_subcategory") or campaign.primary_subcategory or "").strip()
    pairs = valid_category_pairs()
    if (prim_cat, prim_sub) not in pairs:
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="INVALID_CANONICAL_CATEGORY",
            error_summary=f"Non-canonical category pair: {prim_cat} / {prim_sub}.",
            permanent=True,
        )
        return {"job_id": str(job.id), "status": "blocked", "reason": "INVALID_CANONICAL_CATEGORY"}

    default_wiki, default_fam = WIKIMEDIA_DEFAULT_SLOTS.get((prim_cat, prim_sub), ("", campaign.content_family))
    wiki_cat = str(payload.get("wiki_category") or default_wiki).strip()
    content_fam = str(payload.get("content_family") or default_fam or "B").strip().upper()
    target_limit = max(1, int(payload.get("target_limit") or campaign.target_quantity or 4))
    max_pages = max(1, int(payload.get("max_pages") or 3))
    if not wiki_cat:
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="MISSING_WIKI_CATEGORY",
            error_summary=f"No Wikimedia category configured for {prim_cat} / {prim_sub}.",
            permanent=True,
        )
        return {"job_id": str(job.id), "status": "blocked", "reason": "MISSING_WIKI_CATEGORY"}

    storage_root_raw = visual_storage_dir or os.environ.get("AFC_LOCAL_VISUAL_DIR")
    should_download = download_images or os.environ.get("AFC_DOWNLOAD_IMAGES") == "1"
    storage_root: Optional[Path] = None
    if should_download and storage_root_raw:
        storage_root = Path(storage_root_raw)
        storage_root.mkdir(parents=True, exist_ok=True)

    getter = http_get or httpx.get
    try:
        disc = discover_wikimedia_category_references(
            category_title=wiki_cat,
            primary_category=prim_cat,
            primary_subcategory=prim_sub,
            content_family=content_fam,
            limit=target_limit,
            max_pages=max_pages,
            http_get=getter,
        )
        advance_job_checkpoint(db, job_id=job.id, lease_token=lease_token, checkpoint_stage="acquired")

        # Gather existing SHA-256 & perceptual hashes for dedup across runs
        existing_hashes: set[str] = {
            r[0]
            for r in db.execute(select(VisualAssetRow.checksum_sha256)).all()
            if r[0]
        }
        existing_ahashes: list[str] = []
        for (ext_p,) in db.execute(select(CatalogueEntry.extension_payload)).all():
            if isinstance(ext_p, dict) and ext_p.get("image_ahash"):
                existing_ahashes.append(str(ext_p["image_ahash"]))

        accepted_codes: list[str] = []
        rejected_reasons: list[dict[str, str]] = list(disc.get("rejected") or [])
        duplicate_count = 0
        visual_assessments: list[dict[str, Any]] = []
        first_entry_id: Optional[UUID] = None
        now = _utc_now()

        for item in disc.get("accepted") or []:
            # Fencing / cancel check before each item side effect
            live_job = db.execute(
                select(AcquisitionJob)
                .where(AcquisitionJob.id == job.id)
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()
            live_camp = db.get(AcquisitionCampaign, campaign.id)
            if (
                live_job is None
                or live_job.status in ("cancelled", "paused")
                or live_job.lease_token != lease_token
                or live_camp is None
                or live_camp.status in ("cancelled", "paused", "blocked")
            ):
                return {"job_id": str(job.id), "status": "fenced_out", "reason": "CANCELLED_OR_STALE_LEASE"}

            asset_id = str(item["source_product_id"])
            col_code = f"WM-{asset_id.split(':')[-1]}"
            exists_entry = db.execute(
                select(CatalogueEntry).where(CatalogueEntry.collection_code == col_code)
            ).scalar_one_or_none()
            if exists_entry is not None:
                duplicate_count += 1
                continue

            fp: Optional[dict[str, Any]] = None
            raw_bytes: Optional[bytes] = None
            object_key: Optional[str] = None
            if should_download and item.get("image_url"):
                try:
                    img_resp = getter(
                        item["image_url"],
                        headers={"User-Agent": "FansivibeCatalogueResearch/0.1 (noncommercial reference pilot; contact: founder@fansivibe.local)"},
                        timeout=25.0,
                        follow_redirects=True,
                    )
                    img_resp.raise_for_status()
                    raw_bytes = img_resp.content
                    fp = _compute_image_fingerprint(raw_bytes)
                    if fp["checksum_sha256"] in existing_hashes:
                        duplicate_count += 1
                        continue
                    if fp.get("ahash") and any(_ahash_distance(fp["ahash"], h) <= 4 for h in existing_ahashes):
                        duplicate_count += 1
                        continue
                    existing_hashes.add(fp["checksum_sha256"])
                    if fp.get("ahash"):
                        existing_ahashes.append(fp["ahash"])
                    if visual_storage is not None:
                        import asyncio

                        uploaded = asyncio.run(
                            visual_storage.upload_bytes(
                                provider="wikimedia_commons",
                                provider_asset_id=col_code,
                                data=raw_bytes,
                                content_type=fp["mime_type"],
                                expected_checksum_sha256=fp["checksum_sha256"],
                            )
                        )
                        if not uploaded.object_key.startswith("visuals/wikimedia_commons/"):
                            raise ValueError(f"disallowed_object_key_namespace:{uploaded.object_key}")
                        object_key = uploaded.object_key
                    elif storage_root is not None:
                        ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
                        fname = f"{col_code}.{ext_map.get(fp['mime_type'], 'bin')}"
                        fpath = storage_root / fname
                        fpath.write_bytes(raw_bytes)
                        object_key = f"wikimedia_commons/{fname}"
                except Exception as img_exc:
                    rejected_reasons.append({"page_id": asset_id, "title": item["title"], "reason": f"image_fetch_failed:{img_exc}"})
                    continue

            assessment: Optional[dict[str, Any]] = None
            if visual_assess_fn is not None and raw_bytes is not None:
                try:
                    assessment = visual_assess_fn(
                        raw_bytes,
                        title=item["title"],
                        category=prim_cat,
                        subcategory=prim_sub,
                    )
                    visual_assessments.append({"collection_code": col_code, **(assessment or {})})
                except Exception as va_exc:
                    assessment = {"status": "assessment_error", "error": str(va_exc)[:200]}

            enr = enrich_product_fashion_intelligence(
                primary_category=prim_cat,
                primary_subcategory=prim_sub,
                verified_facts={
                    "title": item["title"],
                    "source": "wikimedia_commons",
                    "license": item["license"],
                },
            )
            entry_ext: dict[str, Any] = {
                "source_id": "wikimedia_commons",
                "source_product_id": asset_id,
                "wiki_category": wiki_cat,
                "license": item["license"],
                "artist": item["artist"],
                "attribution_text": item["attribution_text"],
                "source_page_url": item["source_page_url"],
                "rights_status": item["rights_status"],
                "fashion_intelligence": {
                    "enrichment_version": enr.get("enrichment_version"),
                    "style_classification": enr.get("style_classification"),
                    "compatible_garment_categories": enr.get("compatible_garment_categories", []),
                },
            }
            if fp and fp.get("ahash"):
                entry_ext["image_ahash"] = fp["ahash"]
            if assessment is not None:
                entry_ext["_visual_assessment"] = assessment

            entry = CatalogueEntry(
                collection_code=col_code,
                content_family=content_fam,
                primary_category=prim_cat,
                primary_subcategory=prim_sub,
                title=item["title"][:200],
                short_description=item["short_description"][:500],
                review_status="pending_review",
                publication_status="not_published",
                created_by=worker_id,
                updated_by=worker_id,
                extension_payload=entry_ext,
            )
            db.add(entry)
            db.flush()
            vi = VisualItem(
                provider="wikimedia_commons",
                provider_asset_id=asset_id,
                title=item["title"][:200],
                categories=[prim_cat, prim_sub],
                tags=["wikimedia_commons", "noncommercial_reference", wiki_cat],
                creator=item["artist"][:200],
                quality_score=80,
                review_status="pending_review",
                publication_status="not_published",
            )
            db.add(vi)
            db.flush()
            vp = VisualProvenance(
                visual_item_id=vi.id,
                source_page_url=item["source_page_url"],
                provider="wikimedia_commons",
                license_label=item["license"],
                license_source_url=item["source_page_url"],
                attribution_text=item["attribution_text"],
                rights_status=item["rights_status"],
            )
            db.add(vp)
            if fp is not None and object_key is not None:
                va = VisualAssetRow(
                    visual_item_id=vi.id,
                    catalogue_entry_id=entry.id,
                    object_key=object_key,
                    content_type=fp["mime_type"],
                    byte_size=fp["byte_size"],
                    checksum_sha256=fp["checksum_sha256"],
                    pixel_width=fp["pixel_width"],
                    pixel_height=fp["pixel_height"],
                    storage_status="available",
                    collected_at=now,
                )
                db.add(va)
            if first_entry_id is None:
                first_entry_id = entry.id
            accepted_codes.append(col_code)

        db.commit()
        payload.update({
            "wiki_category": wiki_cat,
            "discovered_count": disc.get("discovered", 0),
            "accepted_count": len(accepted_codes),
            "rejected_count": len(rejected_reasons),
            "duplicate_count": duplicate_count,
            "accepted_codes": accepted_codes,
            "rejected_sample": rejected_reasons[:15],
            "visual_assessments_count": len(visual_assessments),
        })
        job_row = db.get(AcquisitionJob, job.id)
        if job_row is not None:
            job_row.payload_json = payload
            db.commit()

        advance_job_checkpoint(
            db,
            job_id=job.id,
            lease_token=lease_token,
            checkpoint_stage="draft_saved",
            next_status="awaiting_founder_review",
            catalogue_entry_id=first_entry_id,
        )
        return {
            "job_id": str(job.id),
            "status": "awaiting_founder_review",
            "source_id": "wikimedia_commons",
            "wiki_category": wiki_cat,
            "primary_category": prim_cat,
            "primary_subcategory": prim_sub,
            "discovered": disc.get("discovered", 0),
            "accepted_count": len(accepted_codes),
            "rejected_count": len(rejected_reasons),
            "duplicate_count": duplicate_count,
            "accepted_codes": accepted_codes,
        }
    except PermissionError:
        db.rollback()
        return {"job_id": str(job.id), "status": "fenced_out", "reason": "STALE_LEASE_OR_CANCELLED"}
    except Exception as exc:
        db.rollback()
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="WIKIMEDIA_DISCOVERY_ERROR",
            error_summary=str(exc),
            permanent=False,
            retry_delay_seconds=5,
        )
        return {"job_id": str(job.id), "status": "retry_scheduled", "reason": str(exc)}


def execute_next_job(
    db: Session,
    *,
    worker_id: str,
    lease_seconds: int = 120,
    screenshot_ocr_fn: Optional[Any] = None,
    http_get: Optional[Any] = None,
    visual_storage_dir: Optional[str] = None,
    visual_storage: Optional[Any] = None,
    download_images: bool = False,
    visual_assess_fn: Optional[Any] = None,
) -> Optional[dict[str, Any]]:
    """Claim and run ONE job end-to-end reusing existing AFC-03E..12E services.

    - Checks cancellation, pause, and source authorization before irreversible draft persistence.
    - Dispatches `wikimedia_commons` jobs to `_execute_wikimedia_job()` (zero founder URLs required).
    - Persists checkpoints (`planned -> acquired -> quality_assessed -> draft_saved -> awaiting_founder_review`).
    - Idempotent draft creation by `collection_code`. Never auto-publishes.
    """
    from app.application.acquisition_service import prepare_assisted_amazon_draft
    from app.application.catalogue_service import CatalogueError, add_offer, create_draft_entry
    from app.infrastructure.db.models import CatalogueEntry

    job = claim_next_job(db, worker_id=worker_id, lease_seconds=lease_seconds)
    if job is None:
        return None
    lease_token = job.lease_token
    campaign = db.get(AcquisitionCampaign, job.campaign_id)
    if campaign is None or campaign.status in ("paused", "cancelled", "blocked", "awaiting_source_authorization"):
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="SOURCE_NOT_AUTHORIZED",
            error_summary="Campaign paused, cancelled, or awaiting source authorization.",
            permanent=True,
        )
        return {"job_id": str(job.id), "status": "blocked", "reason": "SOURCE_NOT_AUTHORIZED"}

    if job.source_id == "wikimedia_commons":
        return _execute_wikimedia_job(
            db,
            job=job,
            campaign=campaign,
            worker_id=worker_id,
            lease_token=lease_token,
            http_get=http_get,
            visual_storage_dir=visual_storage_dir,
            visual_storage=visual_storage,
            download_images=download_images,
            visual_assess_fn=visual_assess_fn,
        )

    payload = dict(job.payload_json or {})
    orig_url = str(payload.get("original_product_url") or "").strip()
    asin = str(payload.get("asin") or job.source_product_id or "").strip().upper()
    if not orig_url:
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="MISSING_EVIDENCE",
            error_summary="Job payload missing original_product_url.",
            permanent=True,
        )
        return {"job_id": str(job.id), "status": "blocked", "reason": "MISSING_EVIDENCE"}

    if payload.get("simulate_transient_error"):
        fail_job(
            db,
            job_id=job.id,
            lease_token=lease_token,
            error_code="TRANSIENT_TIMEOUT",
            error_summary="Simulated transient failure for retry verification.",
            permanent=False,
            retry_delay_seconds=1,
        )
        return {"job_id": str(job.id), "status": "retry_scheduled", "reason": "TRANSIENT_TIMEOUT"}

    try:
        draft_pkg = prepare_assisted_amazon_draft(
            original_product_url=orig_url,
            asin=asin,
            product_info=payload.get("product_info") if isinstance(payload.get("product_info"), dict) else None,
            screenshot_ocr_fn=screenshot_ocr_fn,
            authorized_images=payload.get("authorized_images") if isinstance(payload.get("authorized_images"), list) else None,
            affiliate_short_link=payload.get("affiliate_short_link"),
            expanded_destination_url=payload.get("expanded_destination_url"),
            founder_confirmed=bool(payload.get("founder_confirmed")),
            expected_variant_asin=payload.get("expected_variant_asin"),
            db=db,
            queue_uncertain_matches=bool(payload.get("queue_uncertain_matches", False)),
            actor_id=worker_id,
        )
        advance_job_checkpoint(db, job_id=job.id, lease_token=lease_token, checkpoint_stage="quality_assessed")

        # Hard compliance check before draft persistence (never auto-merge hard identity conflicts)
        id_status = (draft_pkg.get("identity_resolution") or {}).get("status")
        if id_status == "CONFLICT":
            fail_job(
                db,
                job_id=job.id,
                lease_token=lease_token,
                error_code="HARD_IDENTITY_CONFLICT",
                error_summary="Hard product identity conflict; blocked pending founder review.",
                permanent=True,
            )
            return {"job_id": str(job.id), "status": "blocked", "reason": "HARD_IDENTITY_CONFLICT"}

        # Idempotent draft persistence keyed by collection_code
        col_code = str(payload.get("collection_code") or f"{campaign.campaign_code}-{asin or job.id.hex[:8]}").upper()[:64]
        existing = db.execute(
            select(CatalogueEntry).where(CatalogueEntry.collection_code == col_code)
        ).scalar_one_or_none()
        if existing is not None:
            entry_id = existing.id
        else:
            d = draft_pkg.get("draft") or {}
            entry = create_draft_entry(
                db,
                payload={
                    "collection_code": col_code,
                    "content_family": campaign.content_family,
                    "primary_category": campaign.primary_category,
                    "primary_subcategory": campaign.primary_subcategory or "Shirts",
                    "title": d.get("title") or f"Assisted Draft {asin or col_code}",
                    "short_description": (draft_pkg.get("quality_and_content") or {}).get("generated_content", {}).get("summary") or "Assisted collection draft (pending founder review).",
                    "extension_payload": {
                        "prod_brand": d.get("brand"),
                        "fashion_enrichment": draft_pkg.get("fashion_enrichment"),
                        "quality_and_content": draft_pkg.get("quality_and_content"),
                        "visual_rights_status": "VISUAL_RIGHTS_PENDING" if not (draft_pkg.get("images") or {}).get("accepted") else "APPROVED",
                    },
                },
                actor_id=worker_id,
            )
            if d.get("price") is not None:
                add_offer(
                    db,
                    entry_id=entry.id,
                    payload={
                        "retailer_slug": "amazon_in",
                        "retailer_name": "Amazon India",
                        "retailer_domain": "amazon.in",
                        "product_url": orig_url,
                        "affiliate_url": payload.get("affiliate_short_link"),
                        "price": float(d["price"]),
                        "currency": d.get("currency") or "INR",
                        "in_stock": True,
                        "last_checked_at": _utc_now().isoformat(),
                    },
                    actor_id=worker_id,
                )
            entry_id = entry.id

        advance_job_checkpoint(
            db,
            job_id=job.id,
            lease_token=lease_token,
            checkpoint_stage="draft_saved",
            next_status="awaiting_founder_review",
            catalogue_entry_id=entry_id,
        )
        return {
            "job_id": str(job.id),
            "status": "awaiting_founder_review",
            "catalogue_entry_id": str(entry_id),
            "collection_code": col_code,
            "hard_compliance_blockers": (draft_pkg.get("quality_and_content") or {}).get("hard_compliance_blockers") or [],
        }
    except CatalogueError as exc:
        db.rollback()
        fail_job(db, job_id=job.id, lease_token=lease_token, error_code=exc.code, error_summary=exc.message, permanent=True)
        return {"job_id": str(job.id), "status": "blocked", "reason": exc.code}
    except PermissionError:
        db.rollback()
        return {"job_id": str(job.id), "status": "fenced_out", "reason": "STALE_LEASE_OR_CANCELLED"}
    except Exception as exc:
        db.rollback()
        fail_job(db, job_id=job.id, lease_token=lease_token, error_code="EXECUTION_ERROR", error_summary=str(exc), permanent=False)
        return {"job_id": str(job.id), "status": "retry_scheduled", "reason": str(exc)}


def run_worker_loop(
    session_factory: Any,
    *,
    worker_id: str,
    stop_event: Any,
    poll_interval_seconds: float = 1.0,
    max_jobs: Optional[int] = None,
) -> int:
    """AFC-11A — Bounded sequential continuous worker loop with graceful shutdown."""
    processed = 0
    while not stop_event.is_set():
        if max_jobs is not None and processed >= max_jobs:
            break
        with session_factory() as db:
            res = execute_next_job(db, worker_id=worker_id)
        if res is None:
            stop_event.wait(poll_interval_seconds)
            continue
        processed += 1
    return processed


def revoke_and_delete_source_data(
    db: Session,
    *,
    source_id: str,
    actor_id: str,
    visual_storage: Optional[Any] = None,
) -> dict[str, Any]:
    """AFC-11G — Immediate withdrawal + durable source-specific deletion.

    1. Cancels all campaigns & active jobs for `source_id` so stale workers cannot recreate data.
    2. Immediately marks affected `catalogue_entries` as `rights_check_required` (blocks customer access).
    3. Deletes ONLY `source_id`'s `retailer_offers`, `product_observations`, and `product_source_map` rows.
    4. Strictly preserves other retailers' data, user-owned wardrobe items, and authoritative M3 knowledge.
    """
    from app.infrastructure.db.models import (
        CatalogueAuditEvent,
        CatalogueEntry,
        ProductObservation,
        ProductSourceMap,
        Retailer,
        RetailerOffer,
        VisualAssetRow,
        VisualItem,
    )

    src = (source_id or "").strip()
    if not src:
        raise ValueError("source_id is required.")
    now = _utc_now()

    # 1. Stop campaigns & active jobs immediately (stale worker fencing)
    campaigns = db.execute(
        select(AcquisitionCampaign).where(AcquisitionCampaign.source_id == src)
    ).scalars().all()
    for c in campaigns:
        c.status = "cancelled"
        c.updated_at = now
    jobs = db.execute(
        select(AcquisitionJob).where(AcquisitionJob.source_id == src)
    ).scalars().all()
    affected_entry_ids: set[UUID] = set()
    for j in jobs:
        if j.catalogue_entry_id:
            affected_entry_ids.add(j.catalogue_entry_id)
        j.status = "cancelled"
        j.lease_owner = None
        j.lease_token = None
        j.lease_expires_at = None
        j.updated_at = now

    # 2. Immediately block customer visibility on affected catalogue entries & visual items
    # Also sweep entries tagged with extension_payload.source_id == src (e.g. wikimedia_commons).
    for ce in db.execute(select(CatalogueEntry)).scalars().all():
        ext_p = ce.extension_payload if isinstance(ce.extension_payload, dict) else {}
        if ext_p.get("source_id") == src:
            affected_entry_ids.add(ce.id)

    withdrawn_entries = 0
    for eid in affected_entry_ids:
        entry = db.get(CatalogueEntry, eid)
        if entry is not None:
            entry.review_status = "rights_check_required"
            if entry.publication_status == "published":
                entry.publication_status = "unpublished"
                entry.unpublished_at = now
            entry.updated_by = actor_id
            entry.updated_at = now
            withdrawn_entries += 1

    # Withdraw VisualItem & VisualAssetRow records scoped strictly to `src`
    import os
    from pathlib import Path

    vis_items = db.execute(select(VisualItem).where(VisualItem.provider == src)).scalars().all()
    vis_ids = [vi.id for vi in vis_items]
    for vi in vis_items:
        vi.review_status = "rights_check_required"
        vi.publication_status = "unpublished"
        vi.updated_at = now

    removed_assets = 0
    local_root_raw = os.environ.get("AFC_LOCAL_VISUAL_DIR")
    local_root = Path(local_root_raw).resolve() if local_root_raw else None
    if vis_ids:
        assets = db.execute(
            select(VisualAssetRow).where(VisualAssetRow.visual_item_id.in_(vis_ids))
        ).scalars().all()
        for a in assets:
            if visual_storage is not None and a.object_key and a.object_key.startswith(f"visuals/{src}/"):
                import asyncio

                asyncio.run(visual_storage.delete_object(a.object_key))
            elif local_root and a.object_key:
                # Only remove files strictly inside the isolated local visual dir
                candidate = (local_root / Path(a.object_key).name).resolve()
                if local_root in candidate.parents and candidate.is_file():
                    candidate.unlink(missing_ok=True)
            a.storage_status = "removed"
            a.updated_at = now
            removed_assets += 1

    # 3. Delete source-specific records (strictly scoped to `src`)
    deleted_maps = db.execute(
        select(ProductSourceMap).where(ProductSourceMap.source == src)
    ).scalars().all()
    for m in deleted_maps:
        db.delete(m)

    deleted_obs = db.execute(
        select(ProductObservation).where(ProductObservation.source == src)
    ).scalars().all()
    for ob in deleted_obs:
        db.delete(ob)

    ret = db.execute(select(Retailer).where(Retailer.slug == src)).scalar_one_or_none()
    deleted_offers_count = 0
    if ret is not None:
        offers = db.execute(
            select(RetailerOffer).where(RetailerOffer.retailer_id == ret.id)
        ).scalars().all()
        deleted_offers_count = len(offers)
        for off in offers:
            db.delete(off)

    # 4. Minimal non-content audit record (reuse catalogue_service._record_audit)
    from app.application.catalogue_service import _record_audit

    _record_audit(
        db,
        actor_id=actor_id,
        action="revoke_and_delete_source",
        target_type="source",
        target_id=src,
        details={
            "campaigns_cancelled": len(campaigns),
            "jobs_cancelled": len(jobs),
            "entries_withdrawn": withdrawn_entries,
            "visual_items_withdrawn": len(vis_items),
            "visual_assets_removed": removed_assets,
            "source_maps_deleted": len(deleted_maps),
            "observations_deleted": len(deleted_obs),
            "offers_deleted": deleted_offers_count,
        },
    )
    db.commit()
    return {
        "source_id": src,
        "status": "revoked_and_deleted",
        "campaigns_cancelled": len(campaigns),
        "jobs_cancelled": len(jobs),
        "entries_withdrawn": withdrawn_entries,
        "visual_items_withdrawn": len(vis_items),
        "visual_assets_removed": removed_assets,
        "source_maps_deleted": len(deleted_maps),
        "observations_deleted": len(deleted_obs),
        "offers_deleted": deleted_offers_count,
        "other_retailers_preserved": True,
        "wardrobe_and_m3_preserved": True,
    }
