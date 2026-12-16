"""Development-only FFO knowledge overlay built from sealed fixture batches.

This command never writes the authoritative corpus and never activates a
registry. It stages batches through the existing GG3.2 fixture authority in
system temp, then copies only sealed batch directories into a persistent
development overlay and retrieves them through the existing corpus index.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import gettempdir

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.data.ffo import corpus, excel_import, staging_governance as gg  # noqa: E402

REPO = BACKEND.parent
DEFAULT_ROOT = REPO / "dev_knowledge"
BASE_DIGEST = "e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30"
OVERLAY_FORMAT = "fansivibe-dev-knowledge-overlay/1"
SCOPE_FIELDS = ("domain", "sheet", "record_class", "operation", "doc_type", "entity_kind", "doc_id")


def need(condition, message):
    if not condition:
        raise SystemExit(message)


def sha256_file(path: Path) -> str:
    from hashlib import sha256
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def dev_environment():
    env = os.environ.get("FANSIVIBE_ENV", "development").strip().lower()
    need(env not in ("production", "staging"), "development overlay is disabled in production/staging")


def verify_batch(batch: Path, expected_base: str) -> dict:
    batch = batch.resolve()
    need(batch.is_dir(), f"batch not found: {batch}")
    manifest = load_json(batch / "manifest.json")
    need(isinstance(manifest.get("files"), dict), f"invalid batch manifest: {batch}")
    need(manifest.get("plan_id") == batch.name, f"batch plan_id mismatch: {batch}")
    files = manifest["files"]
    for rel, expected in files.items():
        path = batch / rel
        need(path.is_file(), f"batch file missing: {rel}")
        need(sha256_file(path) == expected, f"batch file hash mismatch: {rel}")
    actual = {p.relative_to(batch).as_posix() for p in batch.rglob("*") if p.is_file()} - {"manifest.json"}
    need(actual == set(files), f"batch file set mismatch: {batch}")
    docs = corpus.load_documents(batch / "records")
    record_files = {name for name in files if name.startswith("records/")}
    need(len(docs) == len(record_files), f"record count mismatch: {batch}")
    need(len({d["doc_id"] for d in docs}) == len(docs), f"duplicate record id: {batch}")
    need(all((batch / "records" / f"{d['doc_id']}.json").is_file() for d in docs), f"record filename mismatch: {batch}")
    report_path = batch / "report.json"
    need(report_path.is_file(), f"batch report missing: {batch}")
    report = load_json(report_path)
    base = (report.get("base_binding") or {}).get("manifest_digest")
    need(base == expected_base, f"batch base digest mismatch: {base} != {expected_base}")
    return {
        "batch_id": batch.name,
        "path": str(batch),
        "records": len(docs),
        "base_manifest_digest": base,
        "manifest_sha256": sha256_file(batch / "manifest.json"),
        "docs": docs,
    }


def load_registry(root: Path) -> dict:
    path = root / "registry.json"
    if not path.exists():
        return {"format": OVERLAY_FORMAT, "base_manifest_digest": BASE_DIGEST, "batches": []}
    reg = load_json(path)
    need(reg.get("format") == OVERLAY_FORMAT, "invalid overlay registry")
    need(reg.get("base_manifest_digest") == BASE_DIGEST, "overlay registry base digest changed")
    return reg


def overlay_batches(root: Path) -> list[dict]:
    reg = load_registry(root)
    out = []
    for entry in reg["batches"]:
        batch = root / "batches" / entry["batch_id"]
        info = verify_batch(batch, reg["base_manifest_digest"])
        out.append({**entry, **info})
    return out


def merged(root: Path):
    dev_environment()
    base = corpus.load_documents()
    current = excel_import.build_base_manifest(base)
    need(current["manifest_digest"] == BASE_DIGEST, "authoritative corpus base digest changed; rebase the overlay")
    base_ids = {d["doc_id"] for d in base}
    dev = []
    seen = {}
    for entry in overlay_batches(root):
        for doc in entry["docs"]:
            need(doc["doc_id"] not in seen, f"record appears in more than one overlay batch: {doc['doc_id']}")
            seen[doc["doc_id"]] = entry["batch_id"]
            dev.append(doc)
    ids = set(seen)
    docs = [d for d in base if d["doc_id"] not in ids] + dev
    index = corpus.build_index(docs)
    return base, dev, docs, index, base_ids


def customer_boundary(root, base, dev, index, base_ids):
    base_customer = corpus.customer_canonical_index(corpus.build_index(base))
    base_canon = {canonical for _, canonical in base_customer["by_canonical"]}
    new_overlay = {d.get("canonical_id") for d in dev if d["doc_id"] not in base_ids and d.get("canonical_id")}
    need(new_overlay.isdisjoint(base_canon), "overlay-only identity entered the customer canonical index")
    need(all(d.get("status") == "draft" for d in dev), "overlay contains a non-draft record")
    corpus_dir = corpus.DOCUMENTS_DIR.resolve()
    root = root.resolve()
    need(corpus_dir not in root.parents and root not in corpus_dir.parents, "overlay must stay outside the authoritative corpus")


def cmd_init(args):
    root = Path(args.root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    reg = load_registry(root)
    write_json(root / "registry.json", reg)
    print(root)


def cmd_import_batch(args):
    root = Path(args.root).resolve()
    src = Path(args.batch).resolve()
    reg = load_registry(root)
    info = verify_batch(src, reg["base_manifest_digest"])
    dst = root / "batches" / info["batch_id"]
    if dst.exists():
        verify_batch(dst, reg["base_manifest_digest"])
        status = "existing"
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(src, tmp)
        tmp.replace(dst)
        verify_batch(dst, reg["base_manifest_digest"])
        status = "imported"
    if not any(e["batch_id"] == info["batch_id"] for e in reg["batches"]):
        reg["batches"].append({
            "batch_id": info["batch_id"],
            "source": str(src),
            "records": info["records"],
            "base_manifest_digest": info["base_manifest_digest"],
            "manifest_sha256": info["manifest_sha256"],
            "imported_at": datetime.now(timezone.utc).isoformat(),
        })
        write_json(root / "registry.json", reg)
    print(json.dumps({"status": status, "batch_id": info["batch_id"], "records": info["records"]}))


def cmd_verify(args):
    root = Path(args.root).resolve()
    base, dev, docs, index, base_ids = merged(root)
    customer_boundary(root, base, dev, index, base_ids)
    batch_ids = [e["batch_id"] for e in overlay_batches(root)]
    print(json.dumps({
        "ok": True,
        "batches": len(batch_ids),
        "batch_ids": batch_ids,
        "base_documents": len(base),
        "overlay_documents": len(dev),
        "overlay_creates": sum(1 for d in dev if d["doc_id"] not in base_ids),
        "overlay_updates": sum(1 for d in dev if d["doc_id"] in base_ids),
        "merged_documents": len(docs),
        "indexed_documents": len(index["by_id"]),
        "overlay_statuses": sorted({d.get("status") for d in dev}),
        "base_manifest_digest": BASE_DIGEST,
        "customer_boundary": "unchanged for overlay-only identities",
    }, indent=2))


def cmd_stats(args):
    root = Path(args.root).resolve()
    base, dev, docs, index, base_ids = merged(root)
    by_batch = []
    for entry in overlay_batches(root):
        by_batch.append({
            "batch_id": entry["batch_id"],
            "records": entry["records"],
            "terms": sum(1 for d in entry["docs"] if d["doc_type"] == "term"),
            "rules": sum(1 for d in entry["docs"] if d["doc_type"] == "rule"),
            "relationships": sum(1 for d in entry["docs"] if d["doc_type"] == "relationship"),
            "principles": sum(1 for d in entry["docs"] if d["doc_type"] == "principle"),
        })
    print(json.dumps({"batches": by_batch, "overlay_documents": len(dev), "merged_documents": len(docs)}, indent=2))


def cmd_get(args):
    root = Path(args.root).resolve()
    _, dev, _, index, _ = merged(root)
    doc = index["by_id"].get(args.doc_id)
    need(doc is not None, f"unknown document: {args.doc_id}")
    print(json.dumps(doc, indent=2, ensure_ascii=False))


def cmd_search(args):
    root = Path(args.root).resolve()
    _, dev, _, index, _ = merged(root)
    q = args.query.casefold()
    hits = []
    for doc in index["by_id"].values():
        text = " ".join(str(doc.get(k) or "") for k in ("doc_id", "canonical_id", "alias"))
        name = (doc.get("payload") or {}).get("name") if isinstance(doc.get("payload"), dict) else None
        if q in (text + " " + str(name or "")).casefold():
            hits.append(doc["doc_id"])
    print(json.dumps(sorted(hits), indent=2))


def scope_rows(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [gg.Scope(**{k: (row.get(k) or "").strip() for k in SCOPE_FIELDS}) for row in csv.DictReader(f)]


def allocation_rows(path: Path):
    out = []
    for row in load_json(path):
        scope = row.get("scope") or {}
        out.append(gg.Allocation(
            scope=gg.Scope(**{k: scope[k] for k in SCOPE_FIELDS}),
            proposed_label=row["proposed_label"],
            canonical_id=row.get("canonical_id"),
            name=row["name"],
            aliases=tuple(row.get("aliases") or ()),
            status=row.get("status") or "reserved",
            parent=tuple(row["parent"]) if row.get("parent") is not None else None,
            family=row.get("family"),
            hair_profile_json=row.get("hair_profile_json"),
        ))
    return out


def cmd_stage_fixture(args):
    dev_environment()
    root = Path(args.root).resolve()
    temp = Path(gettempdir()).resolve()
    need(root.is_absolute() and root.resolve() == root and temp in root.parents, "fixture root must resolve strictly under system temp")
    root.mkdir(parents=True, exist_ok=True)
    base = corpus.load_documents()
    manifest = excel_import.build_base_manifest(base)
    if args.expect_base_digest:
        need(manifest["manifest_digest"] == args.expect_base_digest, "current base digest differs from the approved digest")
    scopes = scope_rows(Path(args.scope_csv))
    allocs = allocation_rows(Path(args.allocations)) if args.allocations else []
    now = datetime.now(timezone.utc)
    operational = args.mode == "dev-operational"
    grant = gg.FixtureGrant(
        registry_id=args.registry_id,
        registry_revision=1,
        grant_id=args.grant_id,
        grant_revision=1,
        decision_ref=args.decision_ref,
        authority=args.authority,
        operator=args.operator,
        base_digest=manifest["manifest_digest"],
        root=str(root),
        valid_from=now - timedelta(minutes=1),
        valid_until=now + timedelta(hours=args.valid_hours),
        revocation_ref=args.revocation_ref,
        scopes=tuple(scopes),
        allocations=tuple(allocs),
        format="gg3-o2-update-grant/1" if operational else "gg3.2-fixture-registry/1",
    )
    binding = args.registry_binding or ("dev-scope:" + sha256_file(Path(args.scope_csv)))
    if operational:
        authority = gg.OperationalUpdateAuthority(
            args.registry_id, args.authority, args.operator, root, grant, (), binding)
        def development_commit(auth, base_digest, plan_id, files):
            return gg.commit_fixture(auth, base_digest, plan_id, files)
        commit = development_commit
    else:
        authority = gg.FixtureAuthority(args.registry_id, args.authority, args.operator, root, grant)
        commit = gg.commit_fixture
    claims = Path(args.claims_csv) if args.claims_csv else None
    report = excel_import.run_import(Path(args.workbook), root, manifest, claims,
                                     fixture_authority=authority, _fixture_commit=commit)
    summary = report.get("summary")
    print(json.dumps({"summary": summary, "governance_errors": report.get("governance_errors"),
                      "record_errors": [
                          {"collection_record_id": r.get("collection_record_id"), "outcome": r.get("outcome"),
                           "errors": r.get("errors")}
                          for r in report.get("records", ()) if r.get("errors")
                      ],
                      "staged": report.get("staged"), "batch_id": report.get("batch_id")}, indent=2))
    if not summary or "fatal" in summary:
        raise SystemExit(1)
    if not report.get("staged") or report["staged"].get("status") != "staged":
        raise SystemExit(2)
    print(report["staged"]["path"])


def cmd_validate(args):
    claims = Path(args.claims_csv) if args.claims_csv else None
    base_manifest = load_json(Path(args.base_manifest)) if args.base_manifest else None
    report = excel_import.run_import(Path(args.workbook), None, base_manifest, claims)
    print(json.dumps({"summary": report.get("summary"), "contract_errors": report.get("contract_errors"), "batch_id": report.get("batch_id")}, indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Development-only FFO knowledge overlay")
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    p = sub.add_parser("import-batch"); p.add_argument("--batch", required=True); p.set_defaults(fn=cmd_import_batch)
    sub.add_parser("verify").set_defaults(fn=cmd_verify)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    p = sub.add_parser("get"); p.add_argument("doc_id"); p.set_defaults(fn=cmd_get)
    p = sub.add_parser("search"); p.add_argument("query"); p.set_defaults(fn=cmd_search)
    p = sub.add_parser("validate"); p.add_argument("--workbook", required=True); p.add_argument("--claims-csv"); p.add_argument("--base-manifest"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("stage-fixture")
    p.add_argument("--workbook", required=True)
    p.add_argument("--scope-csv", required=True)
    p.add_argument("--claims-csv")
    p.add_argument("--allocations")
    p.add_argument("--root", required=True)
    p.add_argument("--decision-ref", default="DEC-045")
    p.add_argument("--grant-id", required=True)
    p.add_argument("--revocation-ref", required=True)
    p.add_argument("--registry-id", default="KE6-DEV")
    p.add_argument("--mode", choices=("fixture", "dev-operational"), default="fixture")
    p.add_argument("--registry-binding")
    p.add_argument("--authority", default="dev-steward")
    p.add_argument("--operator", default="dev-operator")
    p.add_argument("--expect-base-digest", default=BASE_DIGEST)
    p.add_argument("--valid-hours", type=int, default=24)
    p.set_defaults(fn=cmd_stage_fixture)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
