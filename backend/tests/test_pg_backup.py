"""Unit tests for backend/scripts/pg_backup.py (FD-P04D-01)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import pytest

from scripts import pg_backup


def test_run_backup_fails_closed_without_env_url(tmp_path, monkeypatch):
    monkeypatch.delenv("BACKUP_DATABASE_URL", raising=False)
    with pytest.raises(SystemExit, match="BACKUP_DATABASE_URL"):
        pg_backup.run_backup(tmp_path)


def test_checksum_roundtrip_and_tamper_detection(tmp_path):
    dump = tmp_path / "sample.dump"
    dump.write_bytes(b"synthetic-pg-dump-bytes")
    sidecar = pg_backup.write_checksum(dump)
    assert sidecar.is_file()
    assert pg_backup.verify_checksum(dump) is True

    dump.write_bytes(b"tampered-bytes")
    assert pg_backup.verify_checksum(dump) is False


def test_prune_expired_dry_run_then_apply(tmp_path):
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)
    old_dump = tmp_path / "old.dump"
    old_dump.write_bytes(b"old")
    old_sha = pg_backup.write_checksum(old_dump)
    new_dump = tmp_path / "new.dump"
    new_dump.write_bytes(b"new")
    new_sha = pg_backup.write_checksum(new_dump)

    old_ts = (now - timedelta(days=35)).timestamp()
    new_ts = (now - timedelta(days=5)).timestamp()
    for p in (old_dump, old_sha):
        os.utime(p, (old_ts, old_ts))
    for p in (new_dump, new_sha):
        os.utime(p, (new_ts, new_ts))

    dry = pg_backup.prune_expired(tmp_path, retention_days=30, apply=False, now=now)
    assert {p.name for p in dry} == {"old.dump", "old.dump.sha256"}
    assert old_dump.exists() and old_sha.exists()

    deleted = pg_backup.prune_expired(tmp_path, retention_days=30, apply=True, now=now)
    assert {p.name for p in deleted} == {"old.dump", "old.dump.sha256"}
    assert not old_dump.exists() and not old_sha.exists()
    assert new_dump.exists() and new_sha.exists()
