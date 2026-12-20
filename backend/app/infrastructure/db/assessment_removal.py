"""Remove an owned assessment projection and its unconfirmed active derivatives."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.api.errors import conflict, not_found
from app.domain.ports.repositories import scalar_attribute_provenance
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.domain.current_hair_beard import DB_TO_WIRE
from app.domain.skin_body_profile import FIELDS
from app.infrastructure.db.models import AnalysisRuns, UserState

REMOVED_RUNS = 'removed_appearance_assessments'


def remove_assessment(db, owner: UUID, run_id: UUID, expected_version: int):
    state = db.scalar(select(UserState).where(UserState.user_id == owner).with_for_update())
    if state is None:
        raise not_found()
    if state.version != expected_version:
        raise conflict('stale_profile')
    run = db.scalar(select(AnalysisRuns).where(
        AnalysisRuns.id == run_id, AnalysisRuns.user_id == owner,
    ).with_for_update())
    if run is None:
        raise not_found()
    if run.run_type not in ('hairstyle', 'grooming', 'outfit') or not run.input_media:
        raise not_found()
    if run.status == 'pending':
        raise conflict('assessment_in_progress')
    preferences = dict(state.preferences or {})
    removed = list(preferences.get(REMOVED_RUNS) or [])
    if str(run_id) in removed:
        return {'status': 'removed', 'version': state.version}
    style = dict(state.style_profile or {})
    for field in set(STYLE_PROFILE_DB_KEYS) | set(DB_TO_WIRE) | set(FIELDS.values()):
        evidence = scalar_attribute_provenance(style, field)
        if (evidence and evidence.get('source_run_id') == str(run_id)
                and evidence.get('confirmed_by_user') is not True
                and evidence.get('source') != 'user'):
            style[field] = None
            style.pop(f'_provenance_{field}', None)
    facial = style.get('facial_profile')
    if isinstance(facial, dict):
        facial = dict(facial)
        subjects = dict(facial.get('subjects') or facial)
        face = subjects.get('face_shape')
        if isinstance(face, dict) and face.get('source_run_id') == str(run_id) and face.get('confirmed_by_user') is not True:
            subjects.pop('face_shape', None)
            style['facial_profile'] = {**facial, 'subjects': subjects} if 'subjects' in facial else subjects
    if style.get('source_run_id') == str(run_id):
        style.pop('source_run_id', None)
    preferences[REMOVED_RUNS] = [*removed, str(run_id)]
    state.style_profile = style
    state.preferences = preferences
    state.version += 1
    state.updated_at = datetime.now(timezone.utc)
    # Keep the original media reference separate. The result is the assessment.
    run.result = None
    run.input_media = {**run.input_media, 'assessmentRemoved': True}
    db.commit()
    return {'status': 'removed', 'version': state.version}
