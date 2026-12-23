"""Run an uploaded scan outside the request using the existing analysis engine.

A PostgreSQL transaction lock prevents concurrent retries processing the same
run. The upload can be resubmitted with the same key after a worker restart.
"""
import hashlib
from io import BytesIO
from types import SimpleNamespace
from sqlalchemy import text
from app.ai.vision_appearance_adapter import OllamaVisionAppearanceAdapter
from app.ai.vision_garment_adapter import OllamaVisionGarmentAdapter
from app.application.analysis import CreateOutfitRun
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from app.infrastructure.db.repositories import AnalysisRunRepositorySQL
from app.infrastructure.db.session import SessionLocal


def process_scan(run_id, user_id, content, content_type, media_ref):
    with SessionLocal() as guard:
        # Stable signed 64-bit key, namespaced to scan processing.
        lock_key = int.from_bytes(run_id.bytes[:8], "big", signed=True)
        locked = guard.execute(text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": lock_key}).scalar_one()
        if not locked:
            return
        with SessionLocal() as db:
            runs = AnalysisRunRepositorySQL(db)
            run = runs.get_for_user(user_id=user_id, run_id=run_id)
            if run is None or run.status != "pending":
                return
            if hashlib.sha256(content).hexdigest() != (run.input_media or {}).get("contentHash"):
                runs.fail(run_id=run_id, user_id=user_id, error={
                    "code": "PROCESSING_FAILURE", "message": "The original scan could not be verified.",
                })
                return
            try:
                use_case = CreateOutfitRun(
                    runs=runs, knowledge=CatalogKnowledgeSource(),
                    appearance_port=OllamaVisionAppearanceAdapter(),
                    garment_port=OllamaVisionGarmentAdapter(), persist_observations=False,
                )
                use_case(user_id=user_id,
                         image=SimpleNamespace(file=BytesIO(content), content_type=content_type, size=len(content)),
                         prepared_run_id=run_id, prepared_media_ref=media_ref)
            except Exception:
                db.rollback()
                runs.fail(run_id=run_id, user_id=user_id, error={
                    "code": "PROCESSING_FAILURE", "message": "The scan could not be completed. Please scan again.",
                })


def recover_pending_scans(storage):
    """Resume interrupted uploads from their owner-scoped private originals.

    Advisory locks in process_scan also protect work already running on another
    instance. Storage failures leave the run pending for a later retry.
    """
    import asyncio
    import re
    from sqlalchemy import select
    from app.infrastructure.db.models import AnalysisRuns

    with SessionLocal() as db:
        rows = db.execute(select(AnalysisRuns.id, AnalysisRuns.user_id, AnalysisRuns.input_media)
            .where(AnalysisRuns.run_type == "outfit", AnalysisRuns.status == "pending",
                   AnalysisRuns.engine_version == "vision-v1")).all()
    for run_id, user_id, media in rows:
        if not isinstance(media, dict) or not media.get("storedPrivate"):
            continue
        key = media.get("key")
        if not isinstance(key, str) or not re.fullmatch(
            rf"users/{user_id}/scans/[0-9a-f-]{{36}}/input\.(jpg|png|webp)", key
        ):
            continue
        try:
            content = asyncio.run(storage.read_object(key, max_bytes=20 * 1024 * 1024))
            process_scan(run_id, user_id, content, media["mediaType"], media)
        except Exception:
            # Never log image bytes or storage keys.
            continue
