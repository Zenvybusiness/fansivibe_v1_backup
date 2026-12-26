import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import dev_knowledge as dk
from app.data.ffo import corpus

VIEWS = ROOT / "dev_knowledge" / "views"
ACTIVE = VIEWS / "active"
DB = VIEWS / "knowledge.sqlite"
EVIDENCE = VIEWS / "evidence_registry.json"
FORMAT = "knowledge-view-v1"


def evidence_id(kind, ref, locator):
    raw = json.dumps([kind, ref, locator], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def domain_of(doc):
    return str(doc.get("entity_kind") or doc.get("doc_type") or "unknown")


def title_of(doc):
    payload = doc.get("payload") or {}
    return str(payload.get("name") or payload.get("label") or doc.get("alias") or doc["doc_id"])


def search_text(doc):
    parts = [title_of(doc), str(doc.get("canonical_id") or ""), domain_of(doc)]
    payload = doc.get("payload") or {}
    parts.append(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    for claim in doc.get("claims") or []:
        parts.append(str(claim.get("statement") or ""))
    parts.append(json.dumps({k: doc.get(k) for k in ("alias", "subject", "object", "rel_type") if doc.get(k)}, ensure_ascii=False))
    return " ".join(parts)


def doc_origin(doc, base_ids):
    return "authoritative" if doc["doc_id"] in base_ids else "overlay"


def connect(read_only=False):
    if read_only:
        if not DB.exists():
            raise SystemExit("index missing; run build first")
        return sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    return sqlite3.connect(DB)


def build(root):
    with dk.knowledge_context(root):
        return _build(root)


def _build(root):
    t0 = time.perf_counter()
    base, dev, docs, index, base_ids = dk.merged(root)
    dk.customer_boundary(root, base, dev, index, base_ids)
    merged_customer = corpus.customer_canonical_index(index)

    tmp = VIEWS / f".build-{os.getpid()}"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp_active = tmp / "active"
    tmp_active.mkdir(parents=True)
    tmp_db = tmp / "knowledge.sqlite"
    tmp_ev = tmp / "evidence_registry.json"

    by_domain = Counter()
    for doc in docs:
        folder = tmp_active / domain_of(doc)
        folder.mkdir(exist_ok=True)
        (folder / f"{doc['doc_id']}.json").write_text(
            json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
        )
        by_domain[domain_of(doc)] += 1

    ev_rows = {}
    ce_rows = []
    for doc in docs:
        for ci, claim in enumerate(doc.get("claims") or []):
            for ev in claim.get("evidence") or []:
                kind = ev.get("kind", "")
                ref = ev.get("doc_id") if kind == "local" else ev.get("reference")
                locator = ev.get("locator") or ""
                eid = evidence_id(kind, ref, locator)
                ev_rows[eid] = {"kind": kind, "ref": ref, "locator": locator}
                ce_rows.append((doc["doc_id"], ci, claim.get("claim_id") or "", claim.get("statement") or "", eid))
    tmp_ev.write_text(
        json.dumps({"format": FORMAT, "count": len(ev_rows), "items": ev_rows}, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    con = sqlite3.connect(tmp_db)
    con.executescript(
        """
        CREATE TABLE documents (
            doc_id TEXT PRIMARY KEY, canonical_id TEXT, doc_type TEXT,
            domain TEXT, status TEXT, language TEXT, origin TEXT, batch_id TEXT,
            title TEXT, doc_json TEXT
        );
        CREATE INDEX idx_documents_domain ON documents(domain);
        CREATE INDEX idx_documents_canonical ON documents(canonical_id);
        CREATE INDEX idx_documents_type ON documents(doc_type);
        CREATE INDEX idx_documents_origin ON documents(origin);
        CREATE TABLE aliases (alias TEXT, canonical_id TEXT, doc_id TEXT);
        CREATE INDEX idx_aliases_alias ON aliases(alias);
        CREATE TABLE relationships (subject TEXT, object TEXT, rel_type TEXT, doc_id TEXT);
        CREATE INDEX idx_rel_subject ON relationships(subject);
        CREATE INDEX idx_rel_object ON relationships(object);
        CREATE TABLE evidence (evidence_id TEXT PRIMARY KEY, kind TEXT, ref TEXT, locator TEXT);
        CREATE TABLE claim_evidence (
            doc_id TEXT, claim_index INTEGER, claim_id TEXT, statement TEXT, evidence_id TEXT
        );
        CREATE INDEX idx_ce_doc ON claim_evidence(doc_id);
        CREATE INDEX idx_ce_evidence ON claim_evidence(evidence_id);
        CREATE VIRTUAL TABLE fts USING fts5(doc_id, canonical_id, domain, title, body, tokenize='unicode61');
        """
    )
    batch_by_id = {}
    for batch in dk.overlay_batches(root):
        if batch.get("superseded_by"):
            continue
        for d in batch["docs"]:
            batch_by_id[d["doc_id"]] = batch["batch_id"]
    con.executemany(
        "INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (
                d["doc_id"], d.get("canonical_id"), d.get("doc_type"), domain_of(d),
                d.get("status"), d.get("language"), doc_origin(d, base_ids),
                batch_by_id.get(d["doc_id"]), title_of(d),
                json.dumps(d, ensure_ascii=False, sort_keys=True),
            )
            for d in docs
        ],
    )
    con.executemany(
        "INSERT INTO fts VALUES (?,?,?,?,?)",
        [(d["doc_id"], d.get("canonical_id") or "", domain_of(d), title_of(d), search_text(d)) for d in docs],
    )
    con.executemany(
        "INSERT INTO aliases VALUES (?,?,?)",
        [(a, c, "") for a, c in index["aliases"].items()] if isinstance(index["aliases"], dict) else [],
    )
    con.executemany(
        "INSERT INTO relationships VALUES (?,?,?,?)",
        [(d.get("subject"), d.get("object"), d.get("rel_type"), d["doc_id"]) for d in docs if d.get("doc_type") == "relationship"],
    )
    con.executemany("INSERT INTO evidence VALUES (?,?,?,?)", [(k, v["kind"], v["ref"], v["locator"]) for k, v in ev_rows.items()])
    con.executemany("INSERT INTO claim_evidence VALUES (?,?,?,?,?)", ce_rows)
    con.commit()
    con.close()

    written = {
        d["doc_id"]: json.loads((tmp_active / domain_of(d) / f"{d['doc_id']}.json").read_text(encoding="utf-8"))
        for d in docs
    }
    expected = {d["doc_id"]: d for d in docs}
    assert written == expected, "view parity mismatch"
    assert len(written) == len(expected), "view count differs from verified active resolver inventory"
    con = sqlite3.connect(tmp_db)
    sqlite_docs = {doc_id: json.loads(doc_json) for doc_id, doc_json in con.execute(
        "SELECT doc_id, doc_json FROM documents"
    )}
    sqlite_fts_ids = {row[0] for row in con.execute("SELECT doc_id FROM fts")}
    con.close()
    assert sqlite_docs == expected, "SQLite document parity mismatch"
    assert sqlite_fts_ids == set(expected), "SQLite search index parity mismatch"
    active_batches = {b["batch_id"] for b in dk.overlay_batches(root) if not b.get("superseded_by")}
    assert set(batch_by_id.values()) <= active_batches, "SQLite references a held or superseded batch"
    assert corpus.customer_canonical_index(corpus.build_index(list(written.values()))) == merged_customer, "customer boundary drift"

    VIEWS.mkdir(parents=True, exist_ok=True)
    old_active = VIEWS / f".active-old-{os.getpid()}"
    if ACTIVE.exists():
        ACTIVE.rename(old_active)
    try:
        os.replace(tmp_active, ACTIVE)
    except Exception:
        if old_active.exists():
            old_active.rename(ACTIVE)
        raise
    if old_active.exists():
        shutil.rmtree(old_active)
    os.replace(tmp_db, DB)
    os.replace(tmp_ev, EVIDENCE)
    shutil.rmtree(tmp)

    elapsed = time.perf_counter() - t0
    view_bytes = sum(f.stat().st_size for f in ACTIVE.rglob("*.json"))
    print(
        json.dumps(
            {
                "build_seconds": round(elapsed, 3),
                "documents": len(docs),
                "domains": len(by_domain),
                "view_files": len(written),
                "sqlite_documents": len(sqlite_docs),
                "sqlite_search_documents": len(sqlite_fts_ids),
                "view_bytes": view_bytes,
                "view_mib": round(view_bytes / 1048576, 2),
                "sqlite_bytes": DB.stat().st_size,
                "sqlite_mib": round(DB.stat().st_size / 1048576, 2),
                "unique_evidence": len(ev_rows),
                "claim_evidence_links": len(ce_rows),
                "parity": "exact",
                "customer_boundary": "unchanged",
            },
            indent=2,
        )
    )


def fts_query(text):
    tokens = re.findall(r"\w+", text, re.UNICODE)
    return " ".join('"' + t.replace('"', '""') + '"*' for t in tokens)


def search(args):
    con = connect(read_only=True)
    clauses = []
    params = []
    q = fts_query(args.query)
    if q:
        clauses.append("fts MATCH ?")
        params.append(q)
    if args.domain:
        clauses.append("d.domain = ?")
        params.append(args.domain)
    if args.type:
        clauses.append("d.doc_type = ?")
        params.append(args.type)
    where = " AND ".join(clauses) if clauses else "1=1"
    t0 = time.perf_counter()
    try:
        rows = con.execute(
            f"SELECT d.doc_id, d.domain, d.doc_type, d.canonical_id, d.title, d.origin "
            f"FROM fts JOIN documents d ON d.doc_id = fts.doc_id WHERE {where} "
            f"ORDER BY bm25(fts, 1, 2, 1, 5, 1) LIMIT ?",
            (*params, args.limit),
        ).fetchall()
    except sqlite3.OperationalError:
        like = f"%{args.query}%"
        rows = con.execute(
            f"SELECT d.doc_id, d.domain, d.doc_type, d.canonical_id, d.title, d.origin "
            f"FROM documents d WHERE (d.title LIKE ? OR d.doc_json LIKE ?) AND {where} LIMIT ?",
            (like, like, *params, args.limit),
        ).fetchall()
    elapsed = (time.perf_counter() - t0) * 1000
    for r in rows:
        print(" | ".join(str(x or "") for x in r))
    print(f"rows={len(rows)} ms={elapsed:.2f}")


def inspect(args):
    con = connect(read_only=True)
    if args.canonical:
        rows = con.execute("SELECT doc_id, domain, doc_type, status, origin FROM documents WHERE canonical_id = ?", (args.canonical,)).fetchall()
        print(json.dumps({"canonical_id": args.canonical, "documents": [list(r) for r in rows]}, indent=2, ensure_ascii=False))
    elif args.domain:
        rows = con.execute("SELECT doc_id, doc_type, title FROM documents WHERE domain = ? ORDER BY doc_id", (args.domain,)).fetchall()
        print(json.dumps({"domain": args.domain, "count": len(rows), "documents": [list(r) for r in rows[:100]]}, indent=2, ensure_ascii=False))
    elif args.relationships:
        rows = con.execute(
            "SELECT subject, rel_type, object, doc_id FROM relationships WHERE subject = ? OR object = ? ORDER BY doc_id",
            (args.relationships, args.relationships),
        ).fetchall()
        print(json.dumps({"node": args.relationships, "relationships": [list(r) for r in rows]}, indent=2, ensure_ascii=False))
    elif args.evidence:
        term = f"%{args.evidence}%"
        rows = con.execute("SELECT evidence_id, kind, ref, locator FROM evidence WHERE evidence_id LIKE ? OR ref LIKE ? OR locator LIKE ?", (term, term, term)).fetchall()
        uses = con.execute(
            "SELECT ce.doc_id, ce.claim_id, ce.statement FROM claim_evidence ce JOIN evidence e ON e.evidence_id = ce.evidence_id "
            "WHERE e.evidence_id LIKE ? OR e.ref LIKE ? OR e.locator LIKE ? LIMIT 100",
            (term, term, term),
        ).fetchall()
        print(json.dumps({"evidence": [list(r) for r in rows[:50]], "usages": [list(r) for r in uses]}, indent=2, ensure_ascii=False))
    elif args.doc_id:
        row = con.execute("SELECT doc_json FROM documents WHERE doc_id = ?", (args.doc_id,)).fetchone()
        if not row:
            raise SystemExit(f"not found: {args.doc_id}")
        doc = json.loads(row[0])
        rels = con.execute("SELECT subject, rel_type, object, doc_id FROM relationships WHERE subject = ? OR object = ?", (args.doc_id, args.doc_id)).fetchall()
        evs = con.execute("SELECT DISTINCT evidence_id FROM claim_evidence WHERE doc_id = ?", (args.doc_id,)).fetchall()
        print(json.dumps({"doc": doc, "relationships": [list(r) for r in rels], "evidence_ids": [r[0] for r in evs]}, indent=2, ensure_ascii=False))
    else:
        raise SystemExit("provide doc_id, --canonical, --domain, --relationships or --evidence")


def stats(args):
    con = connect(read_only=True)
    counts = dict(con.execute("SELECT origin, count(*) FROM documents GROUP BY origin").fetchall())
    print(
        json.dumps(
            {
                "documents": con.execute("SELECT count(*) FROM documents").fetchone()[0],
                "by_origin": counts,
                "domains": con.execute("SELECT count(DISTINCT domain) FROM documents").fetchone()[0],
                "types": dict(con.execute("SELECT doc_type, count(*) FROM documents GROUP BY doc_type").fetchall()),
                "relationships": con.execute("SELECT count(*) FROM relationships").fetchone()[0],
                "unique_evidence": con.execute("SELECT count(*) FROM evidence").fetchone()[0],
                "claim_evidence_links": con.execute("SELECT count(*) FROM claim_evidence").fetchone()[0],
                "view_bytes": sum(f.stat().st_size for f in ACTIVE.rglob("*.json")),
                "sqlite_bytes": DB.stat().st_size,
                "evidence_registry_bytes": EVIDENCE.stat().st_size,
            },
            indent=2,
        )
    )


def main():
    p = argparse.ArgumentParser(description="Generated readable active knowledge view and SQLite index")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("build", "refresh"):
        sp = sub.add_parser(name)
        sp.add_argument("--root", default=str(ROOT / "dev_knowledge"))
    sp = sub.add_parser("search")
    sp.add_argument("query")
    sp.add_argument("--domain")
    sp.add_argument("--type")
    sp.add_argument("--limit", type=int, default=20)
    sp = sub.add_parser("inspect")
    sp.add_argument("doc_id", nargs="?")
    sp.add_argument("--canonical")
    sp.add_argument("--domain")
    sp.add_argument("--relationships")
    sp.add_argument("--evidence")
    sub.add_parser("stats")
    args = p.parse_args()
    if args.cmd in ("build", "refresh"):
        build(Path(args.root))
    elif args.cmd == "search":
        search(args)
    elif args.cmd == "inspect":
        inspect(args)
    else:
        stats(args)


if __name__ == "__main__":
    main()
