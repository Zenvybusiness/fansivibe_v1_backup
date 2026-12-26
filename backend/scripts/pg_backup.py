"""Secret-free PostgreSQL logical backup, integrity check, and retention helper.

Implements the local portion of FD-P04D-01 (RPO 24h, RTO 4h, 30d retention).
Credentials come strictly from the environment (`BACKUP_DATABASE_URL`).
Never schedules production jobs or uploads to remote storage automatically.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import subprocess


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_checksum(dump_path: Path) -> Path:
    digest = sha256_file(dump_path)
    sidecar = dump_path.with_suffix(dump_path.suffix + ".sha256")
    sidecar.write_text(f"{digest}  {dump_path.name}\n", encoding="utf-8")
    return sidecar


def verify_checksum(dump_path: Path) -> bool:
    sidecar = dump_path.with_suffix(dump_path.suffix + ".sha256")
    if not dump_path.is_file() or not sidecar.is_file():
        return False
    expected = sidecar.read_text(encoding="utf-8").strip().split()[0]
    return sha256_file(dump_path) == expected


def prune_expired(backup_dir: Path, *, retention_days: int = 30, apply: bool = False, now: datetime | None = None) -> list[Path]:
    """Return (and optionally delete) `.dump` + `.dump.sha256` older than retention_days."""
    cutoff = (now or datetime.now(timezone.utc)).timestamp() - timedelta(days=retention_days).total_seconds()
    expired: list[Path] = []
    for dump in sorted(backup_dir.glob("*.dump")):
        if dump.stat().st_mtime < cutoff:
            expired.append(dump)
            sidecar = dump.with_suffix(dump.suffix + ".sha256")
            if sidecar.exists():
                expired.append(sidecar)
    if apply:
        for path in expired:
            path.unlink(missing_ok=True)
    return expired


def run_backup(out_dir: Path, *, label: str = "fansivibe") -> Path:
    db_url = os.environ.get("BACKUP_DATABASE_URL", "").strip()
    if not db_url:
        raise SystemExit("BACKUP_DATABASE_URL must be set (refusing implicit credentials).")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dump_path = out_dir / f"{label}_{stamp}.dump"
    subprocess.run(["pg_dump", "-Fc", "-f", str(dump_path), db_url], check=True)
    subprocess.run(["pg_restore", "--list", str(dump_path)], stdout=subprocess.DEVNULL, check=True)
    write_checksum(dump_path)
    return dump_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Fansivibe PostgreSQL logical backup helper (FD-P04D-01).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backup")
    b.add_argument("--out-dir", type=Path, required=True)
    b.add_argument("--label", default="fansivibe")
    v = sub.add_parser("verify")
    v.add_argument("dump_path", type=Path)
    p = sub.add_parser("prune")
    p.add_argument("--backup-dir", type=Path, required=True)
    p.add_argument("--retention-days", type=int, default=30)
    p.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    if args.cmd == "backup":
        path = run_backup(args.out_dir, label=args.label)
        print(f"BACKUP_OK {path}")
    elif args.cmd == "verify":
        ok = verify_checksum(args.dump_path)
        print("CHECKSUM_OK" if ok else "CHECKSUM_FAILED")
        return 0 if ok else 1
    elif args.cmd == "prune":
        removed = prune_expired(args.backup_dir, retention_days=args.retention_days, apply=args.apply)
        mode = "DELETED" if args.apply else "DRY_RUN"
        print(f"{mode} count={len(removed)}")
        for item in removed:
            print(f"  {item.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
