import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
import zipfile
from pathlib import Path, PurePosixPath

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.data.ffo import corpus  # noqa: E402

ARCHIVE_FORMAT = "fansivibe-knowledge-archive/1"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
SLUG = re.compile(r"[^A-Za-z0-9_-]+")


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


def batch_label(batch_dir, batch_id):
    report = batch_dir / "report.json"
    grant = ""
    if report.is_file():
        data = json.loads(report.read_text(encoding="utf-8-sig"))
        grant = str((data.get("authorization") or {}).get("grant_id") or "")
    slug = SLUG.sub("-", grant).strip("-").lower()
    return f"{slug}-{batch_id}.zip" if slug else f"batch-{batch_id}.zip"


def authoritative_label(base_digest):
    return f"authoritative-corpus-{base_digest[:12]}.zip"


def _zip_info(name):
    info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def make_archive(src_dir, out_path, manifest_extra=None):
    src_dir = src_dir.resolve()
    out_path = out_path.resolve()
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


class BatchStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.archives = self.root / "archives"
        self.cache = self.root / "views" / "archive_cache"

    def resolve(self, entry):
        name = entry.get("archive")
        if name:
            archive = self.archives / name
            if not archive.is_file():
                raise ValueError(f"batch archive missing: {name}")
            return extract_archive(archive, self.cache / entry["batch_id"], entry.get("archive_sha256"))
        return self.root / "batches" / entry["batch_id"]

    def authoritative_root(self, reg):
        name = reg.get("authoritative_archive")
        if not name:
            return None
        archive = self.archives / name
        if not archive.is_file():
            raise ValueError(f"authoritative archive missing: {name}")
        return extract_archive(archive, self.cache / "authoritative", reg.get("authoritative_archive_sha256"))

    def authoritative_documents(self, reg):
        extracted = self.authoritative_root(reg)
        if extracted is not None:
            return corpus.load_documents(extracted / "documents")
        return corpus.load_documents()

    def import_batch(self, src_dir, batch_id):
        self.archives.mkdir(parents=True, exist_ok=True)
        out = self.archives / batch_label(src_dir, batch_id)
        info = make_archive(src_dir, out)
        verify_archive(out, info["archive_sha256"], info["archive_entry_hashes"])
        return {k: v for k, v in info.items() if k != "archive_entry_hashes"}

    def verify_registry(self, reg):
        checked = []
        name = reg.get("authoritative_archive")
        if name:
            entries = verify_archive(self.archives / name, reg.get("authoritative_archive_sha256"))
            checked.append({"kind": "authoritative", "archive": name, "sha256": reg.get("authoritative_archive_sha256"), "entries": len(entries)})
        for e in reg["batches"]:
            if e.get("archive"):
                entries = verify_archive(self.archives / e["archive"], e.get("archive_sha256"))
                checked.append({
                    "kind": "batch",
                    "batch_id": e["batch_id"],
                    "archive": e["archive"],
                    "sha256": e.get("archive_sha256"),
                    "entries": len(entries),
                    "superseded": bool(e.get("superseded_by")),
                })
        return checked


def archive_existing(root, knowledge_dir, base_digest, overlay_format="fansivibe-dev-knowledge-overlay/1"):
    root = Path(root).resolve()
    registry_path = root / "registry.json"
    reg = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    if reg.get("format") != overlay_format or reg.get("base_manifest_digest") != base_digest:
        raise ValueError("unexpected overlay registry")
    store = BatchStore(root)
    store.archives.mkdir(parents=True, exist_ok=True)
    changed = False
    for entry in reg["batches"]:
        if entry.get("archive"):
            verify_archive(store.archives / entry["archive"], entry.get("archive_sha256"))
            continue
        src = store.root / "batches" / entry["batch_id"]
        if not src.is_dir():
            raise ValueError(f"loose batch missing: {entry['batch_id']}")
        out = store.archives / batch_label(src, entry["batch_id"])
        info = make_archive(src, out)
        verify_archive(out, info["archive_sha256"], info["archive_entry_hashes"])
        entry["archive"] = info["archive"]
        entry["archive_sha256"] = info["archive_sha256"]
        entry["archive_entries"] = info["archive_entries"]
        changed = True
    name = authoritative_label(base_digest)
    out = store.archives / name
    info = make_archive(knowledge_dir, out, manifest_extra={"base_manifest_digest": base_digest})
    verify_archive(out, info["archive_sha256"], info["archive_entry_hashes"])
    for key, value in (
        ("authoritative_archive", name),
        ("authoritative_archive_sha256", info["archive_sha256"]),
        ("authoritative_archive_entries", info["archive_entries"]),
    ):
        if reg.get(key) != value:
            reg[key] = value
            changed = True
    if changed:
        tmp = registry_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, registry_path)
    return {
        "changed": changed,
        "archives": store.verify_registry(reg),
        "total_archives": len(reg["batches"]) + 1,
    }
