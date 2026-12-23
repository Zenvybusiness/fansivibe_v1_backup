"""Durable, expiring guest outfit jobs; bearer secrets are stored only as hashes."""
import hashlib
import hmac
import json
import logging
from io import BytesIO
from uuid import UUID

logger = logging.getLogger(__name__)

from fastapi import UploadFile
from fastapi.encoders import jsonable_encoder
from starlette.datastructures import Headers
from sqlalchemy import text

from app.infrastructure.db.session import SessionLocal


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def owned_job(db, run_id: UUID, token: str):
    row = db.execute(text("""
        SELECT id, token_hash, status, result, answers, version, expires_at
        FROM guest_outfit_jobs WHERE id = :id AND expires_at > now()
    """), {"id": run_id}).mappings().first()
    if row is None or not hmac.compare_digest(row["token_hash"], token_digest(token)):
        return None
    return row


def prune_expired(db):
    db.execute(text("DELETE FROM guest_outfit_jobs WHERE expires_at <= now()"))
    db.commit()


def process_guest_outfit(run_id: UUID):
    """Process once under a database lock, using the existing guest analysis engine."""
    with SessionLocal() as guard:
        locked = guard.execute(text("SELECT pg_try_advisory_xact_lock(:key)"),
                               {"key": int.from_bytes(run_id.bytes[:8], "big", signed=True)}).scalar_one()
        if not locked:
            return
        with SessionLocal() as db:
            row = db.execute(text("SELECT image_bytes, content_type, status FROM guest_outfit_jobs WHERE id=:id AND expires_at > now()"), {"id": run_id}).mappings().first()
            if row is None or row["status"] != "pending" or not row["image_bytes"]:
                return
            image_bytes, content_type = bytes(row["image_bytes"]), row["content_type"]
        from app.application.analysis import EphemeralOutfitAnalysis
        from app.infrastructure.external.knowledge import CatalogKnowledgeSource
        from app.ai.vision_appearance_adapter import OllamaVisionAppearanceAdapter
        from app.ai.vision_garment_adapter import OllamaVisionGarmentAdapter
        try:
            analyzer = EphemeralOutfitAnalysis(
                knowledge=CatalogKnowledgeSource(),
                appearance_port=OllamaVisionAppearanceAdapter(),
                garment_port=OllamaVisionGarmentAdapter(),
            )
            upload = UploadFile(file=BytesIO(image_bytes), filename="outfit_scan.jpg",
                                headers=Headers({"content-type": content_type}))
            result = analyzer(image=upload)
            result_json = json.dumps(jsonable_encoder(result))
            status = "completed"
        except Exception:
            logger.exception("Guest outfit analysis failed for run_id=%s", run_id)
            result_json = None
            status = "failed"
        with SessionLocal() as db:
            db.execute(text("""
                UPDATE guest_outfit_jobs SET status=:status, result=CAST(:result AS jsonb), image_bytes=NULL
                WHERE id=:id AND status='pending'
            """), {"id": run_id, "status": status, "result": result_json})
            db.commit()

def recover_pending_guest_outfits():
    with SessionLocal() as db:
        prune_expired(db)
        ids = db.execute(text("SELECT id FROM guest_outfit_jobs WHERE status='pending' AND expires_at > now()")).scalars().all()
    for run_id in ids:
        process_guest_outfit(run_id)
