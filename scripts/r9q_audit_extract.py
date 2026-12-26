"""Read-only R9Q corpus inventory from the active SQLite archive index."""
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "dev_knowledge/views/knowledge.sqlite"
OUT = ROOT / "R9Q_inventory.json"
domains = {
    "face": {"face", "facial_feature", "face_shape"},
    "hairstyles": {"hair"}, "beard": {"grooming"}, "colors": {"color"},
    "garments": {"garment", "garment_construction", "fit", "silhouette", "material", "textile", "pattern"},
    "footwear": {"footwear"}, "accessories": {"accessory", "bag", "jewelry"},
    "outfits": {"outfit"}, "aesthetics": {"aesthetic", "culture"},
    "occasions": {"occasion", "climate"}, "trends": {"trend", "trend_signal"},
}
con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
docs = [json.loads(r["doc_json"]) for r in con.execute("select doc_json from documents")]
rows = list(con.execute("select doc_id,canonical_id,doc_type,domain,status,origin,batch_id,title,doc_json from documents"))
evidence_rows = list(con.execute("select * from evidence"))
claim_evidence = list(con.execute("select * from claim_evidence"))

def domain_of(d):
    kind = d.get("entity_kind") or ""
    for name, kinds in domains.items():
        if kind in kinds or (name == "trends" and d.get("domain") == "trend"):
            return name
    return (d.get("domain") or "unclassified").lower()

counts = {}
for name in [*domains, "unclassified"]:
    selected = [d for d in docs if domain_of(d) == name]
    kinds = Counter(d.get("doc_type", "missing") for d in selected)
    claims = [c for d in selected for c in (d.get("claims") or [])]
    evs = [e for c in claims for e in (c.get("evidence") or [])]
    counts[name] = {"terms": kinds["term"], "rules": kinds["rule"], "relationships": kinds["relationship"], "aliases": kinds["alias"], "claims": len(claims), "evidence_references": len(evs), "documents": len(selected)}

sources = defaultdict(lambda: {"source_titles": set(), "publishers": set(), "urls": set(), "internal_references": set(), "source_types": set(), "provenance": set(), "support_levels": set(), "review_statuses": set(), "publication_statuses": set(), "claims": []})
for d in docs:
    prov = d.get("provenance") or {}
    for claim in d.get("claims") or []:
        for ev in claim.get("evidence") or []:
            ref = ev.get("reference") or ev.get("url") or ev.get("doc_id")
            key = str(ev.get("source_id") or ref or ev.get("title") or ev)
            s = sources[key]
            if ev.get("title"): s["source_titles"].add(ev["title"])
            if ev.get("publisher"): s["publishers"].add(ev["publisher"])
            if ev.get("url") or (ev.get("kind") == "external" and ref): s["urls"].add(ev.get("url") or ref)
            if ev.get("doc_id") or (ev.get("kind") == "local" and ref): s["internal_references"].add(ev.get("doc_id") or ref)
            if ev.get("source_type"): s["source_types"].add(ev["source_type"])
            if ev.get("support_level"): s["support_levels"].add(ev["support_level"])
            s["provenance"].add(str(prov.get("source_type") or "missing") + ":" + str(prov.get("source") or "missing"))
            s["review_statuses"].add(str((claim.get("review") or {}).get("status") or "missing"))
            s["publication_statuses"].add(str(d.get("status") or "missing"))
            s["claims"].append({"doc_id":d.get("doc_id"),"claim_id":claim.get("claim_id"),"text":claim.get("text"),"domain":domain_of(d),"evidence_kind":ev.get("kind"),"support_level":ev.get("support_level")})

def norm(v):
    if isinstance(v, set): return sorted(v)
    if isinstance(v, dict): return {k:norm(x) for k,x in v.items()}
    if isinstance(v, list): return [norm(x) for x in v]
    return v

doc_by_id = {d["doc_id"]: d for d in docs}
samples = {}
for name in domains:
    ds = [d for d in docs if domain_of(d)==name and (d.get("claims") or [])]
    samples[name] = [{"doc_id":d.get("doc_id"),"title":d.get("title"),"entity_kind":d.get("entity_kind"),"status":d.get("status"),"provenance":d.get("provenance"),"payload":d.get("payload"),"claims":d.get("claims")} for d in ds[:3]]

result = {"index":str(DB.relative_to(ROOT)),"indexed_documents":len(docs),"sqlite_evidence_rows":len(evidence_rows),"sqlite_claim_evidence_rows":len(claim_evidence),"domain_counts":counts,"status_counts":dict(Counter(d.get("status","missing") for d in docs)),"doc_type_counts":dict(Counter(d.get("doc_type","missing") for d in docs)),"origin_counts":dict(Counter(r["origin"] or "missing" for r in rows)),"source_inventory":norm(sources),"representative_claimed_records":samples,"record_quality_flags":{"missing_provenance":sum(not d.get("provenance") for d in docs),"claims_without_evidence":sum(bool(d.get("claims")) and any(not c.get("evidence") for c in (d.get("claims") or [])) for d in docs),"missing_title":sum(not d.get("title") for d in docs),"missing_publisher_or_source_title_evidence":sum(not ((e.get("publisher") or e.get("title")) if isinstance(e,dict) else False) for d in docs for c in (d.get("claims") or []) for e in (c.get("evidence") or []))}}
OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print(json.dumps({k:result[k] for k in ("indexed_documents","sqlite_evidence_rows","sqlite_claim_evidence_rows","domain_counts","status_counts","doc_type_counts","origin_counts","record_quality_flags")},indent=2))
