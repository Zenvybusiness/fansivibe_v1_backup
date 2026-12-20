from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.errors import register_error_handlers
from app.api.routers.analysis import router
from app.infrastructure.db.session import get_db
from app.application.users import UpdatePreferences
from app.api.errors import ApiError
import pytest


def test_persistent_appearance_uploads_are_unavailable_before_processing():
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_current_user_id] = uuid4
    app.dependency_overrides[get_db] = lambda: object()
    client = TestClient(app)
    for path in ('/v1/analysis/hairstyle', '/v1/analysis/body-appearance'):
        response = client.post(path, files={'image': ('image.jpg', b'not-processed', 'image/jpeg')})
        assert response.status_code == 503
        assert response.json()['error']['code'] == 'APPEARANCE_PHOTO_UNAVAILABLE'


@pytest.mark.parametrize('key', ['username', 'profilePhotoUrl', 'avatar_url'])
def test_identity_settings_cannot_bypass_unavailable_contract(key):
    with pytest.raises(ApiError) as exc:
        UpdatePreferences(user_state=object())(user_id=uuid4(), settings={key: 'untrusted'})
    assert exc.value.status_code == 422
