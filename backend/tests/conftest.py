"""Test fixtures.

DB-backed tests opt in via ``pytestmark = pytest.mark.usefixtures("db")`` and
skip cleanly when PostgreSQL is unreachable (this environment cannot run one;
set `DATABASE_URL` to enable them). When a database IS reachable, the schema
is migrated to `head` once per session and tables are truncated around each
test so every test starts clean.

Unit tests that never touch the database (engine, intent, analysis rules)
do not request the `db` fixture and run everywhere.
"""

from __future__ import annotations

import os
from pathlib import Path

# D-AUTH-1: the shared dev-token fallback (`Bearer dev` → seeded dev
# user) is DISABLED by default and enabled here for the test suite
# only, so the existing suites keep their historical identity while
# production can never silently inherit it. Set before any `app.*`
# import because settings are cached at first access.
os.environ.setdefault("FANSIVIBE_DISABLE_DOTENV", "1")
os.environ.setdefault("FANSIVIBE_ALLOW_DEV_TOKEN", "true")
os.environ.setdefault("FANSIVIBE_AUTH_SECRET", "test-only-auth-secret")
# 21.2: the local auth rate limiter stays OFF for the historical suite
# (deterministic tests must never 429); dedicated rate-limit tests
# enable it explicitly per-test.
os.environ.setdefault("FANSIVIBE_RATE_LIMIT_ENABLED", "false")

# Phase-13: DB-backed tests NEVER touch the authoritative database.
# Set FANSIVIBE_TEST_DATABASE_URL to an isolated database (e.g. the
# `fansivibe_test` database in the same container); without it the
# DB-backed tests skip instead of destroying production QA data.
# Applied to DATABASE_URL BEFORE any `app.*` import: the app session
# factory and alembic's env.py both read the imported `DATABASE_URL`
# constant, so the override must reach the environment first or tests
# would run migrations/writes against the authoritative database.
_TEST_DATABASE_URL = os.environ.get("FANSIVIBE_TEST_DATABASE_URL", "")
if _TEST_DATABASE_URL:
    os.environ["DATABASE_URL"] = _TEST_DATABASE_URL
TEST_DATABASE_URL = _TEST_DATABASE_URL

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.db.session import DATABASE_URL
from tests.db_safety import (
    UnsafeTestDatabaseError,
    validate_isolated_test_url,
    verify_app_session_target,
    verify_isolated_db_connection,
    verify_isolated_test_target,
)

_TRUNCATE = (
    "TRUNCATE catalogue_audit_events, catalogue_revisions, look_components, "
    "catalogue_knowledge_mappings, visual_provenance, visual_assets, visual_items, "
    "catalogue_entries, catalogue_import_batches, "
    "rate_limit_buckets, offer_price_history, retailer_offers, product_variants, retailers, "
    "discovery_events, "
    "media_attention_contributing_records, media_attention_observations, "
    "search_interest_observations, product_observations, "
    "product_source_map, raw_source_records, "
    "products, collection_runs, style_journey_weekly_snapshots, learning_signals, activity_days, saved_looks, "
    "analysis_runs, feedback_events, user_events, wardrobe_wear_events, "
    "wardrobe_wear_groups, user_sessions, user_state, users CASCADE"
)


_BACKEND_DIR = Path(__file__).resolve().parents[1]


def _run_migrations(url: str) -> None:
    verify_isolated_test_target(url)
    config = Config(str(_BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


@pytest.fixture(scope="session")
def migrated_db() -> str:
    if not TEST_DATABASE_URL:
        pytest.skip(
            "FANSIVIBE_TEST_DATABASE_URL is not set — refusing to TRUNCATE "
            "the authoritative database. Create an isolated test database "
            "(e.g. `CREATE DATABASE fansivibe_test`) and set the variable."
        )
    try:
        verify_isolated_test_target(TEST_DATABASE_URL)
    except UnsafeTestDatabaseError as exc:
        pytest.fail(str(exc), pytrace=False)
    except OperationalError:
        pytest.skip(
            "Test PostgreSQL not reachable at FANSIVIBE_TEST_DATABASE_URL."
        )
    _run_migrations(TEST_DATABASE_URL)
    return TEST_DATABASE_URL


@pytest.fixture
def db(migrated_db: str):
    """Session-scoped connection with tables truncated before/after the test."""
    expected_url = validate_isolated_test_url(migrated_db)
    verify_app_session_target(expected_url)
    Session: sessionmaker = make_session(migrated_db)
    engine = Session.kw["bind"]
    try:
        with Session() as session:
            verify_isolated_db_connection(session.connection(), expected_url)
            session.execute(text(_TRUNCATE))
            session.commit()
        yield Session
        with Session() as session:
            verify_isolated_db_connection(session.connection(), expected_url)
            session.execute(text(_TRUNCATE))
            session.commit()
    finally:
        engine.dispose()


def make_session(url: str = DATABASE_URL) -> sessionmaker:
    verified_url = validate_isolated_test_url(url)
    engine = create_engine(verified_url)
    return sessionmaker(bind=engine, expire_on_commit=False, class_=Session)


@pytest.fixture(autouse=True)
def _cleanup_dependency_overrides():
    from app.config.settings import get_settings
    from app.main import app

    yield
    app.dependency_overrides.clear()
    get_settings.cache_clear()
