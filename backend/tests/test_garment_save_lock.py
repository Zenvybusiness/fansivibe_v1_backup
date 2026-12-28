"""Regression tests verifying transaction-scoped advisory lock release in garment_extraction."""

from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import text

from app.application.garment_extraction import _acquire_save_run_lock

pytestmark = pytest.mark.usefixtures("db")


def test_save_run_lock_uses_xact_lock_and_releases_on_commit_rollback_and_exception(db) -> None:
    user_id = uuid4()
    run_id = uuid4()
    lock_key = f"garment_save:{user_id}:{run_id}"

    async def exercise() -> None:
        # 1. Commit releases the lock immediately.
        with db() as s1:
            async with _acquire_save_run_lock(user_id=user_id, run_id=run_id, db=s1):
                s1.commit()
        with db() as probe:
            assert probe.execute(text("SELECT pg_try_advisory_xact_lock(hashtext(:k))"), {"k": lock_key}).scalar() is True
            probe.rollback()

        # 2. Rollback releases the lock immediately.
        with db() as s2:
            async with _acquire_save_run_lock(user_id=user_id, run_id=run_id, db=s2):
                s2.rollback()
        with db() as probe:
            assert probe.execute(text("SELECT pg_try_advisory_xact_lock(hashtext(:k))"), {"k": lock_key}).scalar() is True
            probe.rollback()

        # 3. Unhandled exception inside critical section releases on transaction close.
        with pytest.raises(RuntimeError, match="boom"):
            with db() as s3:
                async with _acquire_save_run_lock(user_id=user_id, run_id=run_id, db=s3):
                    raise RuntimeError("boom")
        with db() as probe:
            assert probe.execute(text("SELECT pg_try_advisory_xact_lock(hashtext(:k))"), {"k": lock_key}).scalar() is True
            probe.rollback()

    asyncio.run(exercise())
