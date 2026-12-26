"""Immutable ZIP storage for authoritative and overlay knowledge."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import time
import zipfile
from functools import lru_cache
from pathlib import Path, PurePosixPath

ARCHIVE_FORMAT = "fansivibe-knowledge-archive/1"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
DEFAULT_KNOWLEDGE_ROOT = Path(__file__).resolve().parents[4] / "dev_knowledge"


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(name):
    if not name or "\\" in name or ":" in name or name.startswith("/") or name.startswith("."):
        raise ValueError(f"unsafe archive path: {name!r}")
    parts = PurePosixPath(name).parts
    if any(p in ("..", "") for p in parts):
        raise ValueError(f"unsafe archive path: {name!r}")
    return name


def _zip_info(name):
    info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def make_archive(src_dir, out_path, manifest_extra=None):
    src_dir = Path(src_dir).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".zip.tmp")
    if tmp.exists():
        tmp.unlink()
    entries = {}
    with zipfile.ZipFile(tmp, "w", compresslevel=9) as zf:
        for f in sorted((p for p in src_dir.rglob("*") if p.is_file()), key=lambda p: p.relative_to(src_dir).as_posix()):
            rel = safe_rel(f.relative_to(src_dir).as_posix())
            raw = f.read_bytes()
            if rel in entries:
                raise ValueError(f"duplicate source entry: {rel}")
            entries[rel] = sha256_bytes(raw)
            zf.writestr(_zip_info(rel), raw)
        if manifest_extra is not None:
            if "manifest.json" in entries:
                raise ValueError("source already contains manifest.json")
            manifest = {"format": ARCHIVE_FORMAT, **manifest_extra, "files": dict(sorted(entries.items()))}
            raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
            entries["manifest.json"] = sha256_bytes(raw)
            zf.writestr(_zip_info("manifest.json"), raw)
    digest = sha256_file(tmp)
    os.replace(tmp, out_path)
    return {"archive": out_path.name, "archive_sha256": digest, "archive_entries": len(entries), "archive_entry_hashes": entries}


def verify_archive(archive_path, expected_sha256=None, expected_entries=None):
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        raise ValueError(f"archive missing: {archive_path.name}")
    if expected_sha256 and sha256_file(archive_path) != expected_sha256:
        raise ValueError(f"archive hash mismatch: {archive_path.name}")
    entries = {}
    manifest = None
    try:
        with zipfile.ZipFile(archive_path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    raise ValueError(f"unexpected directory entry: {info.filename!r}")
                name = safe_rel(info.filename)
                if name in entries:
                    raise ValueError(f"duplicate archive entry: {name}")
                raw = zf.read(info)
                entries[name] = sha256_bytes(raw)
                if name == "manifest.json":
                    manifest = json.loads(raw.decode("utf-8-sig"))
    except zipfile.BadZipFile as exc:
        raise ValueError(f"invalid archive: {archive_path.name}") from exc
    if expected_entries is not None and entries != expected_entries:
        raise ValueError(f"archive entry mismatch: {archive_path.name}")
    if isinstance((manifest or {}).get("files"), dict):
        expected = {k: v for k, v in entries.items() if k != "manifest.json"}
        if manifest["files"] != expected:
            raise ValueError(f"archive manifest mismatch: {archive_path.name}")
    return entries


def _rmtree(path):
    def _fix(func, p, exc):
        try:
            Path(p).chmod(0o700)
            func(p)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_fix)
    else:
        shutil.rmtree(path, onerror=_fix)


def _readonly(path):
    mode = path.stat().st_mode
    path.chmod(mode & ~(stat.S_IWRITE | stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def _move_dir(src, dst):
    for attempt in range(8):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.05 * (attempt + 1))


def extract_archive(archive_path, cache_dir, expected_sha256=None, expected_entries=None):
    entries = verify_archive(archive_path, expected_sha256, expected_entries)
    cache_dir = Path(cache_dir)
    if cache_dir.is_dir():
        cached = {p.relative_to(cache_dir).as_posix(): sha256_file(p) for p in cache_dir.rglob("*") if p.is_file()}
        if cached == entries:
            return cache_dir
    tmp = cache_dir.with_name(cache_dir.name + ".tmp")
    if tmp.exists():
        _rmtree(tmp)
    tmp.mkdir(parents=True)
    with zipfile.ZipFile(archive_path) as zf:
        for info in zf.infolist():
            rel = safe_rel(info.filename)
            dst = tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(zf.read(info))
            _readonly(dst)
    old = cache_dir.with_name(cache_dir.name + ".old")
    if old.exists():
        _rmtree(old)
    if cache_dir.exists():
        _move_dir(cache_dir, old)
    try:
        _move_dir(tmp, cache_dir)
    except Exception:
        if old.exists() and not cache_dir.exists():
            _move_dir(old, cache_dir)
        raise
    if old.exists():
        _rmtree(old)
    return cache_dir


@lru_cache(maxsize=8)
def _authoritative_root_cached(registry_path, registry_sha256):
    path = Path(registry_path)
    reg = json.loads(path.read_text(encoding="utf-8-sig"))
    name = reg.get("authoritative_archive")
    if not name:
        return None
    archive = path.parent / "archives" / name
    if not archive.is_file():
        raise ValueError(f"authoritative archive missing: {name}")
    return extract_archive(
        archive,
        path.parent / "views" / "archive_cache" / "authoritative",
        reg.get("authoritative_archive_sha256"),
    )


def authoritative_root(registry_path=None):
    path = Path(registry_path) if registry_path is not None else DEFAULT_KNOWLEDGE_ROOT / "registry.json"
    if not path.is_file():
        return None
    return _authoritative_root_cached(str(path.resolve()), sha256_bytes(path.read_bytes()))
