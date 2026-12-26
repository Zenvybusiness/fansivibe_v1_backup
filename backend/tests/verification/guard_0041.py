"""Fail closed before pytest imports the application or runs fixtures."""

import os
import socket

import pytest
from alembic import command
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine, make_url

from tests.verification.run_0041 import DATABASE, ROLE, SETTINGS


def check_settings():
    raw = os.environ.get("DATABASE_URL", "")
    url = make_url(raw)
    if (
        raw != os.environ.get("FANSIVIBE_TEST_DATABASE_URL")
        or (url.drivername, url.host, url.port, url.database, url.username, dict(url.query))
        != ("postgresql+psycopg", "127.0.0.1", 5432, DATABASE, ROLE, {})
        or any(os.environ.get(k) != v for k, v in SETTINGS.items())
    ):
        raise RuntimeError("Unsafe 0041 verification settings.")
    return url


def check_target(*, audit=False):
    engine = create_engine(check_settings())
    try:
        with engine.connect() as conn:
            identity = conn.execute(text("""
                SELECT current_database(), current_user, inet_server_port(),
                       pg_get_userbyid(datdba)
                FROM pg_database WHERE datname = current_database()
            """)).one()
            revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalars().all()
            history = conn.execute(text("SELECT to_regclass('public.user_attribute_history')")).scalar()
            if identity != (DATABASE, ROLE, 5432, ROLE) or revision != ["0041"] or history is not None:
                raise RuntimeError("Expected the isolated 0041 target and no history table.")
            if audit:
                quote = conn.dialect.identifier_preparer.quote
                return {
                    name: tuple(conn.execute(text(
                        f"SELECT count(*), coalesce(sum(hashtextextended(to_jsonb(row)::text, 0)), 0) "
                        f"FROM public.{quote(name)} AS row"
                    )).one())
                    for name in inspect(conn).get_table_names(schema="public")
                }
    finally:
        engine.dispose()


def reject_migration(*args, **kwargs):
    raise RuntimeError("Migrations are forbidden during 0041 verification.")


def guard_connection(dialect, connection_record, args, kwargs):
    check_settings()
    if args or any(kwargs.get(key) != expected for key, expected in {
        "host": "127.0.0.1", "port": 5432, "dbname": DATABASE, "user": ROLE,
    }.items()):
        raise RuntimeError("Refusing a connection outside the approved 0041 target.")


def guard_sql(conn, cursor, statement, parameters, context, executemany):
    if statement.lstrip().split(None, 1)[0].upper() in {"TRUNCATE", "DROP", "ALTER", "CREATE"}:
        raise RuntimeError("DDL and truncation are forbidden during verification.")


def pytest_sessionstart(session):
    patch = pytest.MonkeyPatch()
    session.config._verify_socket_patch = patch
    connect = socket.socket.connect

    def loopback_only(sock, address):
        if not isinstance(address, tuple) or address[0] != "127.0.0.1" or address[1] == 11434:
            raise RuntimeError("Provider and non-loopback connections are forbidden.")
        return connect(sock, address)

    patch.setattr(socket.socket, "connect", loopback_only)
    # Register global SQLAlchemy guards only when guard_0041 is active as a pytest plugin,
    # never at module import time during normal test collection.
    event.listen(Engine, "do_connect", guard_connection)
    event.listen(Engine, "before_cursor_execute", guard_sql)
    command.upgrade = command.downgrade = command.stamp = reject_migration
    session.config._verify_baseline = check_target(audit=True)
    print(f"Verified {DATABASE}, role {ROLE}, loopback, 0041, no history table.")


def pytest_collection_modifyitems(items):
    for item in items:
        if {"recording", "migrated_db"}.intersection(item.fixturenames):
            raise pytest.UsageError(f"Unsafe fixture chain: {item.nodeid}")
        if "db" in item.fixturenames and item.path.name != "test_user_model_0041.py":
            raise pytest.UsageError(f"Stock DB fixture is forbidden: {item.nodeid}")


def pytest_sessionfinish(session, exitstatus):
    try:
        final = check_target(audit=True)
        baseline = session.config._verify_baseline
        changed = sorted(table for table in final.keys() | baseline.keys()
                         if final.get(table) != baseline.get(table))
        if changed:
            raise RuntimeError(f"Database contents differ after cleanup: {', '.join(changed)}")
        print("Final 0041, history-disabled and table-content checks passed.")
    finally:
        if event.contains(Engine, "do_connect", guard_connection):
            event.remove(Engine, "do_connect", guard_connection)
        if event.contains(Engine, "before_cursor_execute", guard_sql):
            event.remove(Engine, "before_cursor_execute", guard_sql)
        session.config._verify_socket_patch.undo()
