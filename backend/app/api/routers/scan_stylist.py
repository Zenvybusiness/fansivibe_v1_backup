"""Owner-scoped optional context for an immutable outfit analysis run."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import conflict, not_found, validation
from app.application.scan_stylist import OPTIONS, SKIPPED, scan_stylist_view
from app.infrastructure.db.models import AnalysisRuns, ScanStylistContext
from app.infrastructure.db.repositories import UserStateRepositorySQL
from app.infrastructure.db.session import get_db
from app.domain.facial_profile import project_facial_result

router = APIRouter(prefix="/runs/{run_id}/scan-stylist", tags=["scan stylist"])


class ContextUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: dict[str, str] = Field(max_length=3)
    version: int = Field(ge=0)


def _run(db, user_id, run_id, lock=False):
    query = select(AnalysisRuns).where(AnalysisRuns.id == run_id, AnalysisRuns.user_id == user_id)
    row = db.execute(query.with_for_update() if lock else query).scalar_one_or_none()
    if row is None or row.run_type != "outfit":
        raise not_found()
    return row


def _view(db, run, user_id, context):
    profile = UserStateRepositorySQL(db).get_profile(user_id=user_id)
    view = scan_stylist_view(project_facial_result(run.result or {}), context.answers if context else {},
                             profile.preferences if profile else {})
    return {**view, "version": context.version if context else 0}


@router.get("")
def get_context(run_id: UUID, user_id: UUID = Depends(get_current_user_id), db: Session = Depends(get_db)):
    run = _run(db, user_id, run_id)
    context = db.get(ScanStylistContext, run_id)
    return _view(db, run, user_id, context)


@router.put("")
def update_context(run_id: UUID, payload: ContextUpdate,
                   user_id: UUID = Depends(get_current_user_id), db: Session = Depends(get_db)):
    if any(key not in OPTIONS or value not in (*OPTIONS[key], SKIPPED)
           for key, value in payload.answers.items()):
        raise validation([{"field": "answers", "error": "unsupported answer"}])
    # Lock the existing run even on first write, serializing context creation.
    run = _run(db, user_id, run_id, lock=True)
    context = db.get(ScanStylistContext, run_id)
    if payload.version != (context.version if context else 0):
        raise conflict("stale_version")
    if context is None:
        context = ScanStylistContext(run_id=run_id, user_id=user_id, answers=payload.answers, version=1)
        db.add(context)
    else:
        context.answers = payload.answers
        context.version += 1
        context.updated_at = datetime.now(timezone.utc)
    db.flush()
    result = _view(db, run, user_id, context)
    db.commit()
    return result
