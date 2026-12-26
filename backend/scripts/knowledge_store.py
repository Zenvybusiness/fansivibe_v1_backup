import json
import os
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.data.ffo import corpus  # noqa: E402
from app.data.ffo.archive_store import (  # noqa: E402,F401
    ARCHIVE_FORMAT,
    FIXED_TIME,
    _move_dir,
    _readonly,
    _rmtree,
    _zip_info,
    extract_archive,
    make_archive,
    safe_rel,
    sha256_bytes,
    sha256_file,
    verify_archive,
)

SLUG = re.compile(r"[^A-Za-z0-9_-]+")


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
    loose_docs = Path(knowledge_dir) / "documents"
    if loose_docs.is_dir() and any(loose_docs.glob("*.json")):
        info = make_archive(knowledge_dir, out, manifest_extra={"base_manifest_digest": base_digest})
        verify_archive(out, info["archive_sha256"], info["archive_entry_hashes"])
    else:
        if reg.get("authoritative_archive") != name:
            raise ValueError(f"authoritative archive missing: {name}")
        entries = verify_archive(out, reg.get("authoritative_archive_sha256"))
        info = {
            "archive": name,
            "archive_sha256": reg.get("authoritative_archive_sha256"),
            "archive_entries": len(entries),
        }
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
