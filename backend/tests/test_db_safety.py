"""Focused unit tests for fail-closed database test safety safeguards."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.engine import make_url

from app.config.settings import _DEFAULT_DATABASE_URL
from tests import conftest as test_conftest
from tests.db_safety import (
    UnsafeTestDatabaseError,
    validate_isolated_test_url,
    verify_app_session_target,
    verify_isolated_db_connection,
    verify_isolated_test_target,
)

_VALID_TEST_URL = "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@127.0.0.1:55432/fansivibe_test"


class _FakeResult:
    def __init__(self, row):
        self._row = row

    def one_or_none(self):
        return self._row


class _FakeConnection:
    def __init__(self, row):
        self._row = row
        self.statements: list[str] = []

    def execute(self, stmt, *args, **kwargs):
        self.statements.append(str(stmt))
        return _FakeResult(self._row)


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "",
        "   ",
        "not-a-url",
        "sqlite:///tmp/test.db",
        _DEFAULT_DATABASE_URL,
        "postgresql://fansivibe:fansivibe_dev@localhost:5432/fansivibe",
        "postgresql+psycopg2://fansivibe_test_user:isolated_pw_123@127.0.0.1:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@localhost:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@0.0.0.0:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@127.0.0.1:5432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@127.0.0.1:55432/fansivibe",
        "postgresql+psycopg://fansivibe:isolated_pw_123@127.0.0.1:55432/fansivibe_test",
        "postgresql+psycopg://postgres:isolated_pw_123@127.0.0.1:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:fansivibe_dev@127.0.0.1:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user@127.0.0.1:55432/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@127.0.0.1:55432/fansivibe_test?dbname=fansivibe",
        "postgresql+psycopg://fansivibe_test_user:isolated_pw_123@127.0.0.1:55432/fansivibe_test?sslmode=disable",
    ],
)
def test_validate_isolated_test_url_rejects_unsafe_and_alias_urls(unsafe_url: str) -> None:
    with pytest.raises(UnsafeTestDatabaseError):
        validate_isolated_test_url(unsafe_url)


def test_validate_isolated_test_url_accepts_approved_isolated_target() -> None:
    parsed = validate_isolated_test_url(_VALID_TEST_URL)
    assert parsed.drivername == "postgresql+psycopg"
    assert parsed.host == "127.0.0.1"
    assert parsed.port == 55432
    assert parsed.database == "fansivibe_test"
    assert parsed.username == "fansivibe_test_user"


@pytest.mark.parametrize(
    "bad_row",
    [
        None,
        ("fansivibe", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, False, False, False, False),
        ("fansivibe_test", "fansivibe", "fansivibe_test_admin", "172.17.0.2", 5432, False, False, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe", "172.17.0.2", 5432, False, False, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", None, 5432, False, False, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 9999, False, False, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, True, False, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, False, True, False, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, False, False, True, False),
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, False, False, False, True),
    ],
)
def test_verify_isolated_db_connection_rejects_wrong_identity_or_privileges(bad_row) -> None:
    conn = _FakeConnection(bad_row)
    expected = make_url(_VALID_TEST_URL)
    with pytest.raises(UnsafeTestDatabaseError):
        verify_isolated_db_connection(conn, expected)


def test_verify_isolated_db_connection_accepts_verified_restricted_target() -> None:
    conn = _FakeConnection(
        ("fansivibe_test", "fansivibe_test_user", "fansivibe_test_admin", "172.17.0.2", 5432, False, False, False, False)
    )
    expected = make_url(_VALID_TEST_URL)
    verify_isolated_db_connection(conn, expected)


def test_verify_app_session_target_rejects_authoritative_mismatch(monkeypatch) -> None:
    expected = make_url(_VALID_TEST_URL)
    monkeypatch.setenv("DATABASE_URL", _DEFAULT_DATABASE_URL)
    with pytest.raises(UnsafeTestDatabaseError, match="Process DATABASE_URL"):
        verify_app_session_target(expected)

    monkeypatch.setenv("DATABASE_URL", _VALID_TEST_URL)
    fake_session_mod = SimpleNamespace(
        DATABASE_URL=_DEFAULT_DATABASE_URL,
        engine=SimpleNamespace(url=make_url(_DEFAULT_DATABASE_URL)),
    )
    monkeypatch.setattr("app.infrastructure.db.session.DATABASE_URL", fake_session_mod.DATABASE_URL)
    monkeypatch.setattr("app.infrastructure.db.session.engine", fake_session_mod.engine)
    with pytest.raises(UnsafeTestDatabaseError, match="Application DATABASE_URL"):
        verify_app_session_target(expected)


def test_rejection_occurs_before_migrations_or_session_creation(monkeypatch) -> None:
    upgrade_mock = MagicMock()
    monkeypatch.setattr("tests.conftest.command.upgrade", upgrade_mock)

    with pytest.raises(UnsafeTestDatabaseError):
        test_conftest._run_migrations(_DEFAULT_DATABASE_URL)
    upgrade_mock.assert_not_called()

    with pytest.raises(UnsafeTestDatabaseError):
        test_conftest.make_session(_DEFAULT_DATABASE_URL)


def test_migrated_db_fails_closed_on_unsafe_url_and_skips_when_unset(monkeypatch) -> None:
    run_migrations_mock = MagicMock()
    monkeypatch.setattr(test_conftest, "_run_migrations", run_migrations_mock)

    # Missing URL preserves skip behavior
    monkeypatch.setattr(test_conftest, "TEST_DATABASE_URL", "")
    with pytest.raises(pytest.skip.Exception):
        test_conftest.migrated_db.__wrapped__()
    run_migrations_mock.assert_not_called()

    # Unsafe URL fails closed before migrations
    monkeypatch.setattr(
        test_conftest,
        "TEST_DATABASE_URL",
        "postgresql+psycopg://fansivibe:fansivibe_dev@127.0.0.1:5432/fansivibe",
    )
    with pytest.raises(pytest.fail.Exception):
        test_conftest.migrated_db.__wrapped__()
    run_migrations_mock.assert_not_called()


def test_verify_isolated_test_target_rejects_before_connect_on_unsafe_url(monkeypatch) -> None:
    create_engine_mock = MagicMock()
    monkeypatch.setattr("tests.db_safety.create_engine", create_engine_mock)

    with pytest.raises(UnsafeTestDatabaseError):
        verify_isolated_test_target("postgresql+psycopg://fansivibe_test_user:pw@localhost:5432/fansivibe_test")
    create_engine_mock.assert_not_called()


def test_validate_isolated_test_url_accepts_exact_vc03_profile() -> None:
    vc03_url = "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55433/fansivibe_vc03_test"
    parsed = validate_isolated_test_url(vc03_url)
    assert parsed.host == "127.0.0.1"
    assert parsed.port == 55433
    assert parsed.database == "fansivibe_vc03_test"
    assert parsed.username == "vc03_test"


@pytest.mark.parametrize(
    "bad_vc03_url",
    [
        # Crossed tuple combinations must be rejected
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55432/fansivibe_vc03_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_vc03_pw@127.0.0.1:55433/fansivibe_vc03_test",
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55433/fansivibe_test",
        "postgresql+psycopg://fansivibe_test_user:isolated_vc03_pw@127.0.0.1:55433/fansivibe_test",
        # Remote host / staging / prod / elevated role
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@10.0.0.5:55433/fansivibe_vc03_test",
        "postgresql+psycopg://postgres:isolated_vc03_pw@127.0.0.1:55433/fansivibe_vc03_test",
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55433/fansivibe_staging",
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55433/fansivibe_prod",
    ],
)
def test_validate_isolated_test_url_rejects_mismatched_vc03_tuples(bad_vc03_url: str) -> None:
    with pytest.raises(UnsafeTestDatabaseError):
        validate_isolated_test_url(bad_vc03_url)


def test_verify_isolated_db_connection_vc03_enforces_pg16_and_no_bypassrls() -> None:
    vc03_url = validate_isolated_test_url(
        "postgresql+psycopg://vc03_test:isolated_vc03_pw@127.0.0.1:55433/fansivibe_vc03_test"
    )

    def _make_conn(row):
        c = MagicMock()
        c.engine.url = vc03_url
        c.connection.driver_connection.info.host = "127.0.0.1"
        c.connection.driver_connection.info.port = 55433
        c.connection.driver_connection.info.dbname = "fansivibe_vc03_test"
        c.connection.driver_connection.info.user = "vc03_test"
        c.execute.return_value.one_or_none.return_value = row
        return c

    # Valid PG 16 restricted role
    verify_isolated_db_connection(
        _make_conn(("fansivibe_vc03_test", "vc03_test", "vc03_owner", "127.0.0.1", 55433, False, False, False, False, False, 160016)),
        vc03_url,
    )
    # Wrong PG major version rejected
    with pytest.raises(UnsafeTestDatabaseError):
        verify_isolated_db_connection(
            _make_conn(("fansivibe_vc03_test", "vc03_test", "vc03_owner", "127.0.0.1", 55433, False, False, False, False, False, 150004)),
            vc03_url,
        )
    # BYPASSRLS rejected
    with pytest.raises(UnsafeTestDatabaseError):
        verify_isolated_db_connection(
            _make_conn(("fansivibe_vc03_test", "vc03_test", "vc03_owner", "127.0.0.1", 55433, False, False, False, False, True, 160016)),
            vc03_url,
        )
