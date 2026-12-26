"""KM04 focused tests for compact immutable knowledge archives."""

import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import dev_knowledge as dk
import knowledge_store as ks


def _source(tmp_path):
    src = tmp_path / "src"
    (src / "nested").mkdir(parents=True)
    (src / "a.txt").write_bytes(b"alpha\n")
    (src / "nested" / "b.json").write_bytes(b'{"b": 1}\n')
    return src


def test_archive_roundtrip_is_deterministic_and_verified(tmp_path):
    src = _source(tmp_path)
    first = ks.make_archive(src, tmp_path / "first.zip")
    second = ks.make_archive(src, tmp_path / "second.zip")
    assert first["archive_sha256"] == second["archive_sha256"]
    assert (tmp_path / "first.zip").read_bytes() == (tmp_path / "second.zip").read_bytes()
    entries = ks.verify_archive(tmp_path / "first.zip", first["archive_sha256"], first["archive_entry_hashes"])
    assert set(entries) == {"a.txt", "nested/b.json"}
    extracted = ks.extract_archive(tmp_path / "first.zip", tmp_path / "cache", first["archive_sha256"])
    assert (extracted / "nested" / "b.json").read_bytes() == b'{"b": 1}\n'
    assert ks.extract_archive(tmp_path / "first.zip", extracted, first["archive_sha256"]) == extracted


def test_archive_rejects_corruption_duplicates_and_manifest_drift(tmp_path):
    src = _source(tmp_path)
    info = ks.make_archive(src, tmp_path / "ok.zip")
    corrupted = tmp_path / "corrupt.zip"
    corrupted.write_bytes((tmp_path / "ok.zip").read_bytes() + b"x")
    with pytest.raises(ValueError, match="hash mismatch"):
        ks.verify_archive(corrupted, info["archive_sha256"])
    garbage = tmp_path / "garbage.zip"
    garbage.write_bytes(b"not a zip")
    with pytest.raises(ValueError, match="invalid archive"):
        ks.verify_archive(garbage)
    duplicate = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(duplicate, "w") as zf:
        zf.writestr("a.txt", "1")
        zf.writestr("a.txt", "2")
    with pytest.raises(ValueError, match="duplicate"):
        ks.verify_archive(duplicate)
    drift = tmp_path / "drift.zip"
    with zipfile.ZipFile(drift, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"files": {"a.txt": "wrong"}}))
        zf.writestr("a.txt", "1")
    with pytest.raises(ValueError, match="manifest mismatch"):
        ks.verify_archive(drift)
    for name in ("../evil.txt", "/abs.txt", "a\\b.txt", "a:b.txt", ".hidden", ""):
        with pytest.raises(ValueError, match="unsafe"):
            ks.safe_rel(name)


def test_batch_store_resolves_archives_and_falls_back_to_loose_dirs(tmp_path):
    root = tmp_path / "root"
    store = ks.BatchStore(root)
    assert store.resolve({"batch_id": "loose"}) == root / "batches" / "loose"
    src = tmp_path / "batch"
    (src / "records").mkdir(parents=True)
    (src / "records" / "doc.json").write_text("{}", encoding="utf-8")
    info = ks.make_archive(src, store.archives / "b.zip")
    entry = {"batch_id": "b1", "archive": "b.zip", "archive_sha256": info["archive_sha256"]}
    extracted = store.resolve(entry)
    assert extracted == root / "views" / "archive_cache" / "b1"
    assert (extracted / "records" / "doc.json").read_text(encoding="utf-8") == "{}"
    with pytest.raises(ValueError, match="hash mismatch"):
        store.resolve({**entry, "archive_sha256": "0" * 64})
    with pytest.raises(ValueError, match="missing"):
        store.resolve({**entry, "archive": "absent.zip"})


def test_authoritative_documents_prefers_registered_archive(tmp_path, monkeypatch):
    store = ks.BatchStore(tmp_path / "root")
    src = tmp_path / "authoritative"
    (src / "documents").mkdir(parents=True)
    (src / "documents" / "readme.txt").write_text("no json here", encoding="utf-8")
    info = ks.make_archive(src, store.archives / "auth.zip", manifest_extra={"base_manifest_digest": dk.BASE_DIGEST})
    reg = {"authoritative_archive": "auth.zip", "authoritative_archive_sha256": info["archive_sha256"]}

    calls = []

    def fake_load(path):
        calls.append(path)
        return []

    monkeypatch.setattr(ks.corpus, "load_documents", fake_load)
    assert store.authoritative_documents(reg) == []
    assert calls == [store.cache / "authoritative" / "documents"]
    monkeypatch.setattr(ks.corpus, "load_documents", lambda *a, **k: ["loose"])
    assert store.authoritative_documents({}) == ["loose"]
    with pytest.raises(ValueError, match="hash mismatch"):
        store.authoritative_documents({**reg, "authoritative_archive_sha256": "0" * 64})


def test_failed_import_writes_no_archive_or_registry(tmp_path):
    root = tmp_path / "root"
    bad = tmp_path / "bad-batch"
    bad.mkdir()
    (bad / "manifest.json").write_text("{not-json", encoding="utf-8")
    with pytest.raises((SystemExit, ValueError)):
        dk.cmd_import_batch(SimpleNamespace(root=str(root), batch=str(bad), supersedes=None))
    assert not (root / "archives").exists()
    assert not (root / "registry.json").exists()


def test_corpus_falls_back_to_archive_only_when_loose_default_absent(tmp_path, monkeypatch):
    extracted = tmp_path / "extracted"
    (extracted / "documents").mkdir(parents=True)
    (extracted / "documents" / "d1.json").write_text('{"doc_id": "d1"}', encoding="utf-8")
    (extracted / "relationships").mkdir()
    (extracted / "relationships" / "relationship_types.json").write_text('{"relationships": {}}', encoding="utf-8")
    missing = tmp_path / "loose" / "documents"
    monkeypatch.setattr(ks.corpus, "DOCUMENTS_DIR", missing)
    monkeypatch.setattr(ks.corpus, "_DEFAULT_DOCUMENTS_DIR", missing)
    monkeypatch.setattr(ks.corpus.archive_store, "authoritative_root", lambda: extracted)
    assert ks.corpus.load_documents() == [{"doc_id": "d1"}]
    default_rel = tmp_path / "missing.json"
    assert ks.corpus.knowledge_path(default_rel, "relationships/relationship_types.json") == (
        extracted / "relationships" / "relationship_types.json"
    )
    loose = tmp_path / "custom" / "documents"
    loose.mkdir(parents=True)
    (loose / "local.json").write_text('{"doc_id": "local"}', encoding="utf-8")
    monkeypatch.setattr(ks.corpus, "DOCUMENTS_DIR", loose)
    monkeypatch.setattr(
        ks.corpus.archive_store, "authoritative_root", lambda: pytest.fail("archive should not be read")
    )
    assert ks.corpus.load_documents() == [{"doc_id": "local"}]


def test_archive_build_keeps_registered_archive_without_loose_documents(tmp_path):
    root = tmp_path / "root"
    store = ks.BatchStore(root)
    src = tmp_path / "authoritative"
    (src / "documents").mkdir(parents=True)
    (src / "documents" / "d1.json").write_text('{"doc_id": "d1"}', encoding="utf-8")
    name = ks.authoritative_label(dk.BASE_DIGEST)
    info = ks.make_archive(src, store.archives / name, manifest_extra={"base_manifest_digest": dk.BASE_DIGEST})
    reg = {
        "format": dk.OVERLAY_FORMAT,
        "base_manifest_digest": dk.BASE_DIGEST,
        "batches": [],
        "authoritative_archive": name,
        "authoritative_archive_sha256": info["archive_sha256"],
        "authoritative_archive_entries": info["archive_entries"],
    }
    (root / "registry.json").write_text(json.dumps(reg), encoding="utf-8")
    result = ks.archive_existing(root, tmp_path / "missing-knowledge", dk.BASE_DIGEST, dk.OVERLAY_FORMAT)
    assert result["changed"] is False
    assert result["total_archives"] == 1
    assert result["archives"][0]["entries"] == info["archive_entries"]
    missing = ks.authoritative_label(dk.BASE_DIGEST)
    assert (store.archives / missing).is_file()
