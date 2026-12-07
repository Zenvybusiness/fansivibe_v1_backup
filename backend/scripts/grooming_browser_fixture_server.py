"""Isolated grooming guidance server for K8E.6 browser verification.

Serves the real versioned grooming guidance routes with the existing test-only
synthetic admission and an owner fixture. Never production wiring: the default
admission remains unavailable and this script is not imported by the app.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ.setdefault(
    "FANSIVIBE_CORS_ORIGINS",
    '["http://127.0.0.1:8090","http://localhost:8090"]',
)

from uuid import UUID

import uvicorn

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import grooming_guidance as guidance
from app.application.grooming_eligible import GroomingAdmission
from app.data.ffo import corpus
from app.data.ffo.eligibility import Withdrawals
from app.infrastructure.db.session import get_db
from app.main import app
from tests.test_grooming_interaction import owner
from tests.test_grooming_shared_eligible import release

OWNER_ID = UUID(int=1)
PORT = 8765

_terms = {
    document["canonical_id"]: document
    for document in corpus.load_documents()
    if document["doc_type"] == "term"
}
_fixture, _grants, _pins = release(_terms)
_admission = GroomingAdmission(_fixture.boundary(), _grants, lambda: Withdrawals(1))
_owner_record = owner(
    {},
    {
        "appearance_boundaries": "preserve natural arch",
        "max_budget": 0,
    },
)


class _OwnerFixture:
    def get_profile(self, *, user_id):
        return _owner_record if user_id == OWNER_ID else None


def _no_database():
    raise RuntimeError("isolated fixture server has no database")


app.dependency_overrides[get_db] = _no_database
app.dependency_overrides[get_current_user_id] = lambda: OWNER_ID
app.dependency_overrides[guidance.get_grooming_owner_repository] = _OwnerFixture
app.dependency_overrides[guidance.get_grooming_admission] = lambda: _admission
app.dependency_overrides[ephemeral_rate_limit] = lambda: None


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
