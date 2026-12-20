from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.dialects import postgresql

from app.api.deps import get_current_user_id
from app.api.errors import ApiError, register_error_handlers
from app.api.routers.users import router
from app.infrastructure.db.models import Base
from app.infrastructure.db.personal_data_export import FIELDS, export_personal_data, export_statement
from app.infrastructure.db.session import get_db


def test_every_owned_family_has_an_explicit_export_or_exclusion():
    owned = {t.name for t in Base.metadata.tables.values() if "user_id" in t.c}
    assert owned == (set(FIELDS) - {"users"}) | {"user_sessions", "user_attribute_history"}


@pytest.mark.parametrize("history", [False, True])
def test_query_scopes_every_family_to_authenticated_owner(history):
    owner = uuid4()
    statement = export_statement(owner, history_enabled=history)
    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled)
    for name in FIELDS:
        assert f"{name}.{'id' if name == 'users' else 'user_id'} =" in sql
    assert "discovery_events.guest_session_id IS NULL" in sql
    assert ("user_attribute_history.user_id =" in sql) == history
    assert "password_hash" not in sql and "token_digest" not in sql and "lease_token" not in sql
    assert owner in compiled.params.values()


def fake_session(records):
    return SimpleNamespace(execute=lambda _: SimpleNamespace(
        mappings=lambda: SimpleNamespace(one=lambda: records)))


def test_scope_and_nested_redaction_and_missing_owner():
    records = {key: [] for key in FIELDS}
    records["users"] = [{"id": str(uuid4())}]
    records["saved_looks"] = [{"snapshot": {"title": "Mine", "accessToken": "secret", "imageUrl": "signed"}}]
    data = export_personal_data(fake_session(records), uuid4())
    assert data["records"]["saved_looks"] == [{"snapshot": {"title": "Mine"}}]
    assert set(data["scope"]["includedFamilies"]) == set(FIELDS)
    assert "user_attribute_history" in data["scope"]["excluded"]
    records["users"] = []
    with pytest.raises(ApiError) as error:
        export_personal_data(fake_session(records), uuid4())
    assert error.value.status_code == 404


def test_endpoint_uses_authenticated_identity_and_no_store(monkeypatch):
    import app.infrastructure.db.personal_data_export as module
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(router)
    owner = uuid4()
    app.dependency_overrides[get_current_user_id] = lambda: owner
    app.dependency_overrides[get_db] = lambda: object()
    seen = []
    def export(db, actual_owner, **kwargs):
        seen.append(actual_owner)
        return {"schemaVersion": 1, "records": {}, "scope": {}}
    monkeypatch.setattr(module, "export_personal_data", export)
    response = TestClient(app).get(f"/v1/users/me/export?user_id={uuid4()}")
    assert response.status_code == 200
    assert seen == [owner]
    assert "no-store" in response.headers["cache-control"]


def test_endpoint_rejects_unauthenticated_request():
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: object()
    # HTTPBearer rejects a missing credential before any export query.
    response = TestClient(app, raise_server_exceptions=False).get("/v1/users/me/export")
    assert response.status_code in (401, 403)
