from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.infrastructure.db.assessment_removal import REMOVED_RUNS, remove_assessment


class Session:
    def __init__(self, state, run):
        self.rows = iter([state, run])
        self.committed = False
        self.statements = []

    def scalar(self, statement):
        self.statements.append(statement)
        return next(self.rows)

    def commit(self):
        self.committed = True


def test_removal_preserves_independent_confirmed_values():
    run_id = uuid4()
    style = {'face_shape': 'oval', '_provenance_face_shape': {
        'value': 'oval', 'source': 'model', 'source_run_id': str(run_id)},
        'skin_tone': 'warm', '_provenance_skin_tone': {
        'value': 'warm', 'source': 'model', 'source_run_id': str(run_id), 'confirmed_by_user': True}}
    state = SimpleNamespace(style_profile=style, preferences={}, version=3, updated_at=None)
    run = SimpleNamespace(run_type='hairstyle', input_media={'key': 'owned'}, status='completed', result={})
    db = Session(state, run)
    owner = uuid4()
    assert remove_assessment(db, owner, run_id, 3)['version'] == 4
    assert owner in db.statements[1].compile().params.values()
    assert run_id in db.statements[1].compile().params.values()
    assert state.style_profile['face_shape'] is None
    assert state.style_profile['skin_tone'] == 'warm'
    assert state.preferences[REMOVED_RUNS] == [str(run_id)]
    assert run.result is None and db.committed


def test_missing_owner_or_stale_version_never_commits():
    state = SimpleNamespace(version=2)
    for db, version in [(Session(None, None), 2), (Session(state, None), 2), (Session(state, None), 1)]:
        with pytest.raises(ApiError):
            remove_assessment(db, uuid4(), uuid4(), version)
        assert not db.committed
