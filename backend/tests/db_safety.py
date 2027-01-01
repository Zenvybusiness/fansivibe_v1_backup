"""Fail-closed database identity and isolation verification for PostgreSQL tests."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from app.config.settings import _DEFAULT_DATABASE_URL

APPROVED_TEST_DB_NAME = "fansivibe_test"
APPROVED_TEST_DB_ROLE = "fansivibe_test_user"
APPROVED_TEST_DB_OWNER = "fansivibe_test_admin"
APPROVED_TEST_DB_HOST = "127.0.0.1"
APPROVED_TEST_DB_PORT = 55432
APPROVED_TEST_DB_DRIVER = "postgresql+psycopg"

VC03_TEST_DB_NAME = "fansivibe_vc03_test"
VC03_FRESH_TEST_DB_NAME = "fansivibe_vc03_fresh_test"
VC03_TEST_DB_ROLE = "vc03_test"
VC03_TEST_DB_PORT = 55433


@dataclass(frozen=True)
class ApprovedTestProfile:
    host: str
    port: int
    database: str
    role: str
    owner: str | None
    require_pg16: bool = False
    forbid_bypassrls: bool = False


APPROVED_TEST_PROFILES: dict[tuple[str, int, str, str], ApprovedTestProfile] = {
    (APPROVED_TEST_DB_HOST, APPROVED_TEST_DB_PORT, APPROVED_TEST_DB_NAME, APPROVED_TEST_DB_ROLE): ApprovedTestProfile(
        host=APPROVED_TEST_DB_HOST,
        port=APPROVED_TEST_DB_PORT,
        database=APPROVED_TEST_DB_NAME,
        role=APPROVED_TEST_DB_ROLE,
        owner=APPROVED_TEST_DB_OWNER,
        require_pg16=False,
        forbid_bypassrls=False,
    ),
    (APPROVED_TEST_DB_HOST, VC03_TEST_DB_PORT, VC03_TEST_DB_NAME, VC03_TEST_DB_ROLE): ApprovedTestProfile(
        host=APPROVED_TEST_DB_HOST,
        port=VC03_TEST_DB_PORT,
        database=VC03_TEST_DB_NAME,
        role=VC03_TEST_DB_ROLE,
        owner=None,
        require_pg16=True,
        forbid_bypassrls=True,
    ),
    (APPROVED_TEST_DB_HOST, VC03_TEST_DB_PORT, VC03_FRESH_TEST_DB_NAME, VC03_TEST_DB_ROLE): ApprovedTestProfile(
        host=APPROVED_TEST_DB_HOST,
        port=VC03_TEST_DB_PORT,
        database=VC03_FRESH_TEST_DB_NAME,
        role=VC03_TEST_DB_ROLE,
        owner=None,
        require_pg16=True,
        forbid_bypassrls=True,
    ),
}


class UnsafeTestDatabaseError(RuntimeError):
    """Raised when a test database target fails fail-closed isolation checks."""


def _parse_url(raw_url: str, *, label: str) -> URL:
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise UnsafeTestDatabaseError(f"{label} must be a non-empty database URL.")
    try:
        return make_url(raw_url.strip())
    except ArgumentError as exc:
        raise UnsafeTestDatabaseError(f"{label} is not a valid SQLAlchemy URL.") from exc


def _url_identity_tuple(url: URL) -> tuple[str, str | None, int | None, str | None, str | None, dict[str, Any]]:
    return (
        url.drivername,
        url.host,
        url.port,
        url.database,
        url.username,
        dict(url.query),
    )


def validate_isolated_test_url(
    raw_url: str,
    *,
    default_url: str = _DEFAULT_DATABASE_URL,
) -> URL:
    """Validate that a test URL strictly targets the approved isolated PostgreSQL instance."""
    url = _parse_url(raw_url, label="FANSIVIBE_TEST_DATABASE_URL")
    authoritative = _parse_url(default_url, label="_DEFAULT_DATABASE_URL")

    if url.get_backend_name() != "postgresql":
        raise UnsafeTestDatabaseError(
            f"Refusing non-PostgreSQL test backend {url.get_backend_name()!r}."
        )
    if url.drivername != APPROVED_TEST_DB_DRIVER:
        raise UnsafeTestDatabaseError(
            f"Refusing ambiguous driver {url.drivername!r}; expected {APPROVED_TEST_DB_DRIVER!r}."
        )
    if url.host != APPROVED_TEST_DB_HOST:
        raise UnsafeTestDatabaseError(
            f"Refusing non-loopback or alias host {url.host!r}; expected {APPROVED_TEST_DB_HOST!r}."
        )
    if url.port == authoritative.port or url.database == authoritative.database or url.username == authoritative.username:
        raise UnsafeTestDatabaseError(
            f"Refusing authoritative default target element ({url.username!r}@{url.host}:{url.port}/{url.database})."
        )
    profile_key = (url.host, url.port, url.database, url.username)
    if profile_key not in APPROVED_TEST_PROFILES:
        raise UnsafeTestDatabaseError(
            f"Refusing unapproved isolated test target {url.username!r}@{url.host}:{url.port}/{url.database}; "
            f"expected one of {sorted(APPROVED_TEST_PROFILES.keys())}."
        )
    if not url.password or url.password == authoritative.password:
        raise UnsafeTestDatabaseError(
            "Refusing missing or authoritative default password for isolated test database."
        )
    if url.query:
        raise UnsafeTestDatabaseError(
            f"Refusing URL query parameters {sorted(url.query.keys())!r} that may alias connection targets."
        )
    return url


def verify_app_session_target(expected_url: URL) -> None:
    """Verify env DATABASE_URL and app SessionLocal/engine match the isolated test target."""
    from app.infrastructure.db import session as db_session

    expected_identity = _url_identity_tuple(expected_url)

    env_db_url = os.environ.get("DATABASE_URL", "")
    if env_db_url:
        parsed_env = _parse_url(env_db_url, label="DATABASE_URL")
        if _url_identity_tuple(parsed_env) != expected_identity:
            raise UnsafeTestDatabaseError(
                "Process DATABASE_URL does not match verified FANSIVIBE_TEST_DATABASE_URL."
            )

    app_db_url = _parse_url(db_session.DATABASE_URL, label="app.infrastructure.db.session.DATABASE_URL")
    if _url_identity_tuple(app_db_url) != expected_identity:
        raise UnsafeTestDatabaseError(
            "Application DATABASE_URL does not match verified isolated test target."
        )

    engine_url = db_session.engine.url
    if _url_identity_tuple(engine_url) != expected_identity:
        raise UnsafeTestDatabaseError(
            "Application SessionLocal engine does not match verified isolated test target."
        )


def verify_isolated_db_connection(connection: Any, expected_url: URL) -> None:
    """Verify live PostgreSQL database, owner, endpoint, and restricted role privileges."""
    engine = getattr(connection, "engine", None)
    if engine is not None and _url_identity_tuple(engine.url) != _url_identity_tuple(expected_url):
        raise UnsafeTestDatabaseError(
            "Connection engine URL does not match verified isolated test target."
        )

    profile = APPROVED_TEST_PROFILES.get(
        (expected_url.host, expected_url.port, expected_url.database, expected_url.username)
    )
    if profile is None:
        raise UnsafeTestDatabaseError(
            f"Unapproved isolated test target profile for {expected_url.username!r}@{expected_url.host}:{expected_url.port}/{expected_url.database}."
        )

    raw_conn = getattr(connection, "connection", None)
    driver_conn = getattr(raw_conn, "driver_connection", None) if raw_conn is not None else None
    info = getattr(driver_conn, "info", None) if driver_conn is not None else None
    if info is not None:
        if info.host != profile.host or int(info.port) != profile.port:
            raise UnsafeTestDatabaseError(
                f"Driver endpoint {info.host!r}:{info.port!r} does not match "
                f"{profile.host}:{profile.port}."
            )
        if info.dbname != profile.database or info.user != profile.role:
            raise UnsafeTestDatabaseError(
                f"Driver target {info.user!r}@{info.dbname!r} does not match "
                f"{profile.role}@{profile.database}."
            )

    row = connection.execute(
        text(
            """
            SELECT
                current_database(),
                current_user,
                pg_get_userbyid(d.datdba),
                host(inet_server_addr()),
                inet_server_port(),
                r.rolsuper,
                r.rolcreatedb,
                r.rolcreaterole,
                r.rolreplication,
                r.rolbypassrls,
                current_setting('server_version_num')::int
            FROM pg_database d
            JOIN pg_roles r ON r.rolname = current_user
            WHERE d.datname = current_database()
            """
        )
    ).one_or_none()

    if row is None:
        raise UnsafeTestDatabaseError("Could not resolve current PostgreSQL role identity.")

    if len(row) == 9:
        # Backward-compat with legacy 9-tuple test fakes
        (
            current_db,
            current_role,
            db_owner,
            server_host,
            server_port,
            is_super,
            can_createdb,
            can_createrole,
            can_repl,
        ) = row
        can_bypassrls = False
        server_version_num = None
    else:
        (
            current_db,
            current_role,
            db_owner,
            server_host,
            server_port,
            is_super,
            can_createdb,
            can_createrole,
            can_repl,
            can_bypassrls,
            server_version_num,
        ) = row

    if current_db != profile.database or current_db != expected_url.database:
        raise UnsafeTestDatabaseError(
            f"Connected database {current_db!r} does not match approved {profile.database!r}."
        )
    if current_role != profile.role or current_role != expected_url.username:
        raise UnsafeTestDatabaseError(
            f"Connected role {current_role!r} does not match approved {profile.role!r}."
        )
    if profile.owner is not None and db_owner != profile.owner:
        raise UnsafeTestDatabaseError(
            f"Database owner {db_owner!r} does not match isolated admin {profile.owner!r}."
        )
    if not server_host or server_port not in {5432, profile.port}:
        raise UnsafeTestDatabaseError(
            f"Connected server endpoint {server_host!r}:{server_port!r} is not an approved TCP target."
        )
    if profile.require_pg16:
        if server_version_num is None or not (160000 <= int(server_version_num) < 170000):
            raise UnsafeTestDatabaseError(
                f"VC-03 test target requires PostgreSQL 16; got server_version_num={server_version_num!r}."
            )
    if any((is_super, can_createdb, can_createrole, can_repl)) or (profile.forbid_bypassrls and can_bypassrls):
        raise UnsafeTestDatabaseError(
            f"Role {current_role!r} holds forbidden elevated privileges "
            f"(super={is_super}, createdb={can_createdb}, createrole={can_createrole}, repl={can_repl}, bypassrls={can_bypassrls})."
        )


def verify_isolated_test_target(
    raw_url: str,
    *,
    verify_app_session: bool = True,
) -> URL:
    """Validate URL, app session target, and live connection identity before destructive operations."""
    expected_url = validate_isolated_test_url(raw_url)
    if verify_app_session:
        verify_app_session_target(expected_url)

    engine = create_engine(expected_url)
    try:
        with engine.connect() as conn:
            verify_isolated_db_connection(conn, expected_url)
    finally:
        engine.dispose()
    return expected_url
