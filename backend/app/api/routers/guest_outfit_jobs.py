"""Expiring bearer-owned guest outfit analysis and stylist context."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.errors import conflict, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application.image_validation import validate_and_normalize_upload
from app.application.scan_stylist import OPTIONS, SKIPPED, scan_stylist_view
from app.infrastructure.db.guest_outfit_jobs import owned_job, process_guest_outfit, prune_expired, token_digest
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/outfit/guest-jobs", tags=["guest outfit"])


class GuestAnswers(BaseModel):
    answers: dict[str, str] = Field(max_length=3)
    version: int = Field(ge=0)


def _token(value: str) -> str:
    if len(value) < 32 or len(value) > 128:
        raise validation([{"field": "guest_token", "error": "invalid guest session token"}])
    return value


@router.post("", status_code=202)
def create_guest_job(
    background: BackgroundTasks,
    image: UploadFile = File(...),
    guest_token: str = Header(alias="X-Guest-Scan-Token"),
    idempotency_key: str = Header(alias="Idempotency-Key"),
    _: None = Depends(ephemeral_rate_limit),
    db: Session = Depends(get_db),
):
    token = _token(guest_token)
    if not 1 <= len(idempotency_key) <= 100:
        raise validation([{"field": "idempotency_key", "error": "invalid key"}])
    content, _ = validate_and_normalize_upload(image)
    digest, content_hash = token_digest(token), hashlib.sha256(content).hexdigest()
    prune_expired(db)
    existing = db.execute(text("""
        SELECT id, content_hash, status FROM guest_outfit_jobs
        WHERE token_hash=:token_hash AND request_key=:request_key
    """), {"token_hash": digest, "request_key": idempotency_key}).mappings().first()
    if existing:
        if existing["content_hash"] != content_hash:
            raise conflict("duplicate")
        if existing["status"] == "pending":
            background.add_task(process_guest_outfit, existing["id"])
        return {"run_id": existing["id"]}
    run_id = uuid4()
    inserted = db.execute(text("""
        INSERT INTO guest_outfit_jobs
        (id, token_hash, request_key, content_hash, content_type, image_bytes, status, expires_at)
        VALUES (:id, :token_hash, :request_key, :content_hash, :content_type, :image_bytes,
                'pending', :expires_at)
        ON CONFLICT (token_hash, request_key) DO NOTHING RETURNING id
    """), {"id": run_id, "token_hash": digest, "request_key": idempotency_key,
           "content_hash": content_hash, "content_type": image.content_type,
           "image_bytes": content, "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)}).scalar_one_or_none()
    if inserted is None:
        concurrent = db.execute(text("""
            SELECT id, content_hash, status FROM guest_outfit_jobs
            WHERE token_hash=:token_hash AND request_key=:request_key
        """), {"token_hash": digest, "request_key": idempotency_key}).mappings().one()
        if concurrent["content_hash"] != content_hash:
            raise conflict("duplicate")
        run_id = concurrent["id"]
    db.commit()
    if inserted is not None or (inserted is None and concurrent["status"] == "pending"):
        background.add_task(process_guest_outfit, run_id)
    return {"run_id": run_id}


@router.get("/{run_id}")
def get_guest_job(run_id: UUID, guest_token: str = Header(alias="X-Guest-Scan-Token"),
                  db: Session = Depends(get_db)):
    prune_expired(db)
    row = owned_job(db, run_id, _token(guest_token))
    if row is None:
        raise not_found()
    return {"status": row["status"], "result": row["result"]}


@router.get("/{run_id}/stylist")
def get_guest_stylist(run_id: UUID, guest_token: str = Header(alias="X-Guest-Scan-Token"),
                      db: Session = Depends(get_db)):
    prune_expired(db)
    row = owned_job(db, run_id, _token(guest_token))
    if row is None:
        raise not_found()
    return {**scan_stylist_view(row["result"] or {}, row["answers"] or {}), "version": row["version"]}


@router.put("/{run_id}/stylist")
def put_guest_stylist(run_id: UUID, payload: GuestAnswers,
                      guest_token: str = Header(alias="X-Guest-Scan-Token"),
                      db: Session = Depends(get_db)):
    if any(key not in OPTIONS or value not in (*OPTIONS[key], SKIPPED)
           for key, value in payload.answers.items()):
        raise validation([{"field": "answers", "error": "unsupported answer"}])
    prune_expired(db)
    row = owned_job(db, run_id, _token(guest_token))
    if row is None:
        raise not_found()
    if payload.version != row["version"]:
        raise conflict("stale_version")
    updated = db.execute(text("""
        UPDATE guest_outfit_jobs SET answers=CAST(:answers AS jsonb), version=version+1
        WHERE id=:id AND version=:version
    """), {"id": run_id, "version": payload.version, "answers": json.dumps(payload.answers)})
    if updated.rowcount != 1:
        raise conflict("stale_version")
    db.commit()
    return {**scan_stylist_view(row["result"] or {}, payload.answers), "version": payload.version + 1}
