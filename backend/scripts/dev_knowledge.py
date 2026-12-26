"""Development-only FFO knowledge overlay built from sealed fixture batches.

This command never writes the authoritative corpus and never activates a
registry. It stages batches through the existing GG3.2 fixture authority in
system temp, then copies only sealed batch directories into a persistent
development overlay and retrieves them through the existing corpus index.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import gettempdir

BACKEND = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
for _p in (BACKEND, SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from app.data.ffo import corpus, excel_import, staging_governance as gg  # noqa: E402
import knowledge_store as ks  # noqa: E402

REPO = BACKEND.parent
DEFAULT_ROOT = REPO / "dev_knowledge"
BASE_DIGEST = "58b1e6fb070ffc2830038985ac44b84099ab328a32d2975b6bd7330cb0e0cbb2"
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
    store = ks.BatchStore(root)
    out = []
    for entry in reg["batches"]:
        try:
            batch = store.resolve(entry)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc))
        info = verify_batch(batch, reg["base_manifest_digest"])
        out.append({**entry, **info})
    return out


@contextmanager
def knowledge_context(root: Path):
    root = Path(root).resolve()
    try:
        extracted = ks.BatchStore(root).authoritative_root(load_registry(root))
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
    token = corpus.set_knowledge_root(extracted)
    try:
        yield
    finally:
        corpus.reset_knowledge_root(token)


def merged(root: Path):
    dev_environment()
    reg = load_registry(root)
    try:
        base = ks.BatchStore(root).authoritative_documents(reg)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
    with knowledge_context(root):
        current = excel_import.build_base_manifest(base)
        need(current["manifest_digest"] == BASE_DIGEST, "authoritative corpus base digest changed; rebase the overlay")
        base_ids = {d["doc_id"] for d in base}
        dev = []
        seen = {}
        for entry in overlay_batches(root):
            if entry.get("superseded_by"):
                continue
            for doc in entry["docs"]:
                need(doc["doc_id"] not in seen, f"record appears in more than one overlay batch: {doc['doc_id']}")
                seen[doc["doc_id"]] = entry["batch_id"]
                dev.append(doc)
        ids = set(seen)
        docs = [d for d in base if d["doc_id"] not in ids] + dev
        index = corpus.build_index(docs)
    return base, dev, docs, index, base_ids


def customer_boundary(root, base, dev, index, base_ids):
    with knowledge_context(root):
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
    store = ks.BatchStore(root)
    existing = next((e for e in reg["batches"] if e["batch_id"] == info["batch_id"]), None)
    if existing is not None:
        verify_batch(store.resolve(existing), reg["base_manifest_digest"])
        status = "existing"
        archived = None
    else:
        archived = store.import_batch(src, info["batch_id"])
        status = "imported"
    supersedes = args.supersedes or []
    known = {e["batch_id"] for e in reg["batches"]}
    for old in supersedes:
        need(old in known, f"superseded batch not in registry: {old}")
        need(old != info["batch_id"], "batch cannot supersede itself")
    if existing is None:
        entry = {
            "batch_id": info["batch_id"],
            "source": str(src),
            "records": info["records"],
            "base_manifest_digest": info["base_manifest_digest"],
            "manifest_sha256": info["manifest_sha256"],
            "imported_at": datetime.now(timezone.utc).isoformat(),
        }
        entry.update(archived)
        reg["batches"].append(entry)
    for e in reg["batches"]:
        if e["batch_id"] in supersedes:
            e["superseded_by"] = info["batch_id"]
    for e in reg["batches"]:
        if e["batch_id"] == info["batch_id"] and supersedes:
            e["supersedes"] = supersedes
    write_json(root / "registry.json", reg)
    print(json.dumps({"status": status, "batch_id": info["batch_id"], "records": info["records"], "supersedes": supersedes}))


def cmd_archive_build(args):
    root = Path(args.root).resolve()
    dev_environment()
    result = ks.archive_existing(root, corpus.DOCUMENTS_DIR.parent, BASE_DIGEST, OVERLAY_FORMAT)
    print(json.dumps(result, indent=2))


def cmd_archive_verify(args):
    root = Path(args.root).resolve()
    reg = load_registry(root)
    try:
        checked = ks.BatchStore(root).verify_registry(reg)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
    print(json.dumps({"ok": True, "archives": len(checked), "checked": checked}, indent=2))


def cmd_verify(args):
    root = Path(args.root).resolve()
    base, dev, docs, index, base_ids = merged(root)
    with knowledge_context(root):
        customer_boundary(root, base, dev, index, base_ids)
        batches = overlay_batches(root)
    batch_ids = [e["batch_id"] for e in batches]
    print(json.dumps({
        "ok": True,
        "batches": len(batch_ids),
        "active_batches": sum(1 for e in batches if not e.get("superseded_by")),
        "superseded_batches": [e["batch_id"] for e in batches if e.get("superseded_by")],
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
    development = args.mode == "dev-knowledge"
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
        format=("gg3-o2-update-grant/1" if operational
                else "gg3-dev-knowledge-grant/1" if development else "gg3.2-fixture-registry/1"),
    )
    binding = args.registry_binding or ("dev-scope:" + sha256_file(Path(args.scope_csv)))
    if operational:
        authority = gg.OperationalUpdateAuthority(
            args.registry_id, args.authority, args.operator, root, grant, (), binding)
        def development_commit(auth, base_digest, plan_id, files):
            return gg.commit_fixture(auth, base_digest, plan_id, files)
        commit = development_commit
    elif development:
        authority = gg.DevelopmentKnowledgeAuthority(
            args.registry_id, args.authority, args.operator, root, grant, (), binding)
        commit = gg.commit_fixture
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


def compare_decisions(root: Path) -> dict:
    from app.application.hairstyle_consumer import evaluate_hairstyle_internal
    from app.application.knowledge_resolution import resolve_domain_knowledge
    from app.domain.services.context_builder import ContextBuilder
    from app.domain.services.knowledge_resolver import KnowledgeQuery

    dev_environment()
    root = root.resolve()
    base, dev, docs, index, base_ids = merged(root)
    customer_boundary(root, base, dev, index, base_ids)
    ctx = ContextBuilder.build()
    queries = (
        KnowledgeQuery(domain="hair", concept="hair-box-braids", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="hair", concept="hair-natural-swept-back", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="grooming", concept="grooming-anchor-beard", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="color", concept="color-chocolate-brown", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="garment", concept="shirt", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="garment", concept="pleat", usage_purpose="internal_inspection"),
    )
    results = {}
    for label, corpus_documents in (("authoritative", base), ("development_overlay", docs)):
        combined = resolve_domain_knowledge(
            ctx,
            decision_task="r4_development_integration",
            domain="hair",
            queries=queries,
            corpus_documents=corpus_documents,
            isolated_inspection=True,
            usage_purpose="internal_inspection",
        )
        hairstyle = evaluate_hairstyle_internal(
            ctx,
            queries=(
                KnowledgeQuery(domain="hair", concept="hair-textured-quiff", usage_purpose="internal_inspection"),
                KnowledgeQuery(domain="hair", concept="hair-box-braids", usage_purpose="internal_inspection"),
            ),
            corpus_documents=corpus_documents,
            isolated_inspection=True,
            usage_purpose="internal_inspection",
        )
        results[label] = {
            "snapshot_digest": combined.knowledge_result.snapshot_digest,
            "missing_information_count": len(combined.missing_information),
            "items": [
                {
                    "domain": item.domain,
                    "concept": item.requested_concept,
                    "status": item.resolution_status,
                    "doc_id": item.doc_id,
                    "eligible": item.eligibility.eligible,
                    "customer_eligible": item.eligibility.customer_eligible,
                    "reason": item.eligibility.reason,
                    "claims": len(item.claims),
                    "relationships": len(item.relationships),
                    "attributes": len(item.attributes),
                }
                for item in combined.knowledge_result.items
            ],
            "hairstyle_trace": [
                {
                    "concept": entry.requested_knowledge,
                    "resolved": entry.resolved,
                    "eligible": entry.eligible,
                    "claim_reference_count": entry.claim_reference_count,
                }
                for entry in hairstyle.trace.knowledge_entries
            ],
            "hairstyle_top": hairstyle.recommendation.top.name,
            "consumed_by_evaluator": any(
                entry.consumed_by_evaluator for entry in hairstyle.trace.knowledge_entries
            ),
        }
    return {
        "base_documents": len(base),
        "overlay_documents": len(dev),
        "merged_documents": len(docs),
        "customer_terms": len(corpus.customer_canonical_index(index)["by_canonical"]),
        "authoritative": results["authoritative"],
        "development_overlay": results["development_overlay"],
    }


def cmd_compare(args):
    root = Path(args.root).resolve()
    with knowledge_context(root):
        print(json.dumps(compare_decisions(root), indent=2))


_CANDIDATE_CONCEPTS = {
    "textured_quiff": "hair-textured-quiff",
    "classic_pompadour": "hair-classic-pompadour",
    "side_part": "hair-classic-side-part",
    "brushed_up_undercut": "hair-brushed-up-undercut",
}
_NEED_CAPABILITIES = {
    "volume_lift": ("lifted_front",),
    "textured_finish": ("separated_top",),
    "short_sides": ("compact_sides", "disconnected_sides"),
    "side_part": ("parted_side",),
    "sweep_back": ("backward_sweep",),
    "retained_length": ("retained_top_length",),
    "professional": ("parted_side", "blended_sides", "tapered_nape"),
    "low_maintenance": ("parted_side", "compact_sides", "blended_sides"),
}
_NEED_RULE_KEYWORDS = {
    "low_maintenance": ("no between-cut upkeep", "refresh internal layers"),
    "professional": ("conservative side-parted cut",),
    "natural_pattern": ("natural curl pattern", "moisturizing care"),
}
_MAX_CANDIDATE_DELTA = 0.08

# These exact draft claims support conditional guidance, never suitability points.
_PRACTICAL_HAIR_RULES = {
    "classic_pompadour": (
        ("rule-hairstyle-feasibility-daily-direction-reset-and-lift", "draft-r9e1bb-04", "styling_budget"),
        ("rule-hairstyle-lifted-style-dry-hold-check", "draft-r9e1bb-03", "length"),
    ),
    "side_part": (("rule-hairstyle-classic-natural-side-part-profile", "draft-r9e1bb-05", "growth"),),
    "textured_quiff": (("rule-hairstyle-lifted-quiff-construction", "draft-r9e1bb-10", "missing_information"),),
}


def _capabilities(attrs):
    construction = attrs.get("construction") or {}
    regions = construction.get("regions") or {}
    front = regions.get("front") or {}
    top = regions.get("top") or {}
    sides = regions.get("sides") or {}
    crown = regions.get("crown") or {}
    nape = regions.get("nape") or {}
    return {
        "lifted_front": front.get("volume") == "lifted" and front.get("direction") == "upward",
        "separated_top": construction.get("finish") == "separated" or top.get("arrangement") == "separated",
        "blended_sides": sides.get("connection") == "blended",
        "disconnected_sides": sides.get("connection") == "disconnected",
        "compact_sides": sides.get("length") == "compact",
        "retained_top_length": top.get("length") == "retained" or front.get("length") == "retained",
        "parted_side": construction.get("part_placement") == "side" or attrs.get("family") == "parted",
        "backward_sweep": top.get("direction") == "backward" or crown.get("direction") == "backward",
        "tapered_nape": nape.get("transition") == "tapered",
    }


def _context_needs(ctx):
    hair = ctx.appearance.hair
    text = " ".join(
        str(v or "")
        for v in (
            ctx.goals.appearance_goals,
            ctx.preferences.dislikes_note,
            ctx.preferences.appearance_boundaries,
            ctx.request.occasion,
            *(g.desired_outcome or "" for g in (ctx.goals.structured_goals or ())),
        )
    ).lower()
    style = (ctx.appearance.style_type or "").lower()
    needs = set()
    if any(k in text for k in ("volume", "lift", "height")):
        needs.add("volume_lift")
    if any(k in text for k in ("textured", "texture", "messy", "casual")):
        needs.add("textured_finish")
    if "short sides" in text or "undercut" in text or "fade" in text or (hair.hair_length_category or "").lower() == "short":
        needs.add("short_sides")
    if "side part" in text or "parted" in text or "side" in (hair.hair_growth_direction or "").lower():
        needs.add("side_part")
    if "swept back" in text or "backward" in text or "slick" in text:
        needs.add("sweep_back")
    if "retain length" in text or (hair.hair_length_category or "").lower() == "medium":
        needs.add("retained_length")
    if any(k in text for k in ("office", "professional", "formal", "classic", "business")) or style in ("classic", "professional", "business"):
        needs.add("professional")
    if any(k in text for k in ("low maintenance", "low-maintenance", "minimal upkeep", "easy upkeep")) or (
        ctx.request.request_styling_minutes is not None and ctx.request.request_styling_minutes <= 5
    ):
        needs.add("low_maintenance")
    if (hair.hair_texture or "").lower() in ("curly", "coily"):
        needs.add("natural_pattern")
    return needs


def _eligible_rules(corpus_index, needs):
    matched = {}
    for need_name in needs:
        keywords = _NEED_RULE_KEYWORDS.get(need_name, ())
        if not keywords:
            continue
        for doc_id, doc in sorted(corpus_index["by_id"].items()):
            if doc.get("doc_type") != "rule" or doc.get("status") != "draft":
                continue
            if doc.get("entity_kind") != "hair":
                continue
            effect = str((doc.get("payload") or {}).get("effect") or "").lower()
            if any(keyword in effect for keyword in keywords):
                claims = doc.get("claims") or []
                if any(c.get("evidence") and c.get("support") != "unsupported" for c in claims):
                    matched[need_name] = (doc_id, str((doc.get("payload") or {}).get("effect") or "")[:160], claims[0].get("support", "limited"))
                    break
    return matched


def build_hairstyle_signals(combined_input, corpus_index):
    """Derive bounded, evidence-aware hairstyle evaluation signals from resolved FFO drafts."""
    dev_environment()
    ctx = combined_input.context_result.context
    needs = _context_needs(ctx)
    rules = _eligible_rules(corpus_index, needs)
    eligible_items = {
        item.identity.canonical_id: item
        for item in combined_input.knowledge_result.items
        if (
            item.eligibility.eligible
            and not item.eligibility.customer_eligible
            and item.lifecycle_status == "draft"
            and item.usage_purpose == "internal_inspection"
            and item.evidence_available
            and item.identity is not None
            and item.identity.canonical_id is not None
            and all(c.support != "unsupported" for c in item.claims)
        )
    }
    face = (ctx.appearance.face.face_shape or "").lower()
    signals = {}
    for candidate_id, canonical in _CANDIDATE_CONCEPTS.items():
        item = eligible_items.get(canonical)
        if item is None:
            continue
        caps = _capabilities(item.attributes)
        contributions = []
        for need_name in sorted(needs):
            matched = [c for c in _NEED_CAPABILITIES.get(need_name, ()) if caps.get(c)]
            if not matched:
                continue
            rule = rules.get(need_name)
            weight = 0.02 * len(matched) + (0.01 if rule else 0.0)
            detail = ", ".join(f"{c}=true" for c in matched)
            extra = f"; supporting rule {rule[0]} ({rule[2]} support): {rule[1]}" if rule else ""
            contributions.append(
                {
                    "canonical_id": canonical,
                    "doc_id": item.doc_id,
                    "rule_ids": (rule[0],) if rule else (),
                    "claim_ids": tuple(c.claim_id for c in item.claims),
                    "attribute_paths": tuple(f"payload.profile.{c}" for c in matched),
                    "need": need_name,
                    "weight": weight,
                    "support": "limited",
                    "reason": f"Development FFO draft (limited support) {canonical}: structured {detail} matches {need_name} need{extra}.",
                }
            )
        if face in ("round", "square", "rectangular") and caps.get("lifted_front"):
            contributions.append(
                {
                    "canonical_id": canonical,
                    "doc_id": item.doc_id,
                    "rule_ids": (),
                    "claim_ids": tuple(c.claim_id for c in item.claims),
                    "attribute_paths": ("payload.profile.construction.front.volume", "payload.profile.construction.volume_placement"),
                    "need": "appearance_compatibility",
                    "weight": 0.0,
                    "support": "limited",
                    "reason": f"Development FFO draft (limited support) {canonical}: front-volume construction grounds existing {face} face-shape lift fit.",
                }
            )
        if contributions:
            signals[candidate_id] = {
                "score_delta": round(min(_MAX_CANDIDATE_DELTA, sum(c["weight"] for c in contributions)), 2),
                "reasons": tuple(c["reason"] for c in contributions),
                "contributions": tuple(contributions),
                "capabilities": tuple(sorted(k for k, v in caps.items() if v)),
                "needs": tuple(sorted(needs)),
            }
    resolved_rules = {item.doc_id: item for item in combined_input.knowledge_result.items
                      if item.doc_type == "rule" and item.lifecycle_status == "draft"
                      and item.usage_purpose == "internal_inspection"
                      and item.eligibility.internal_inspection_allowed
                      and item.eligibility.eligible and not item.eligibility.customer_eligible}
    hair = ctx.appearance.hair
    for candidate_id in ctx.preferences.preferred_look_ids:
        if candidate_id in ctx.preferences.excluded_look_ids:
            continue
        for rule_id, claim_id, finding in _PRACTICAL_HAIR_RULES.get(candidate_id, ()):
            item = resolved_rules.get(rule_id)
            claim = next((c for c in item.claims if c.claim_id == claim_id), None) if item else None
            if not claim or claim.support not in ("supported", "limited") or not claim.evidence:
                continue
            if not all(e.resolved and e.kind == "external" and e.locator for e in claim.evidence):
                continue
            personal = {}
            missing = []
            if finding == "styling_budget":
                minutes = ctx.request.request_styling_minutes
                if minutes is None:
                    missing.append("request.request_styling_minutes")
                else:
                    personal["request.request_styling_minutes"] = minutes
                note = "Confirm willingness to use the described tools; feasibility within the styling budget is unestablished."
            else:
                fields = {"length": ("hair_length_cm", "hair_length_category"),
                          "growth": ("hair_growth_direction", "cowlick_present"),
                          "missing_information": ("hair_texture", "hair_density", "hair_length_cm")}[finding]
                for field in fields:
                    value = getattr(hair, field, None)
                    path = "appearance.hair." + field
                    if value is None or value == "":
                        missing.append(path)
                    else:
                        personal[path] = value
                note = "Personal construction feasibility remains unestablished; confirm the relevant observations."
            reason = (f"Conditional development guidance ({claim.support} support; {rule_id}): {claim.statement} "
                      f"Reported inputs: {personal or 'none'}. Clarify: {', '.join(missing) or 'dry technique response'}. {note}")
            contribution = {"canonical_id": _CANDIDATE_CONCEPTS[candidate_id], "doc_id": rule_id,
                            "rule_ids": (rule_id,), "claim_ids": (claim_id,),
                            "attribute_paths": (f"claims[{claim_id}].statement", f"claims[{claim_id}].evidence"),
                            "personal_fields": personal, "missing_personal_fields": tuple(missing),
                            "need": finding, "weight": 0.0, "support": claim.support, "reason": reason}
            signal = signals.setdefault(candidate_id, {"score_delta": 0.0, "reasons": (), "contributions": (),
                                                       "capabilities": (), "needs": ()})
            signal["reasons"] += (reason,)
            signal["contributions"] += (contribution,)
            signal["needs"] = tuple(sorted(set(signal["needs"]) | {finding}))
    return signals


_PILOT_SCENARIOS = (
    ("S01_oval_baseline", {"face": "oval", "skin": "w02", "body": "slim", "style": "smart_casual", "goals": None, "occasion": None, "texture": "straight", "length": "short", "styling_minutes": None}),
    ("S02_round_volume_goal", {"face": "round", "skin": "w03", "body": "athletic", "style": "casual", "goals": "Add height and volume on top", "occasion": None, "texture": "straight", "length": "short", "styling_minutes": None}),
    ("S03_office_side_part", {"face": "square", "skin": "w02", "body": "broad", "style": "classic", "goals": "Professional polished look", "occasion": "office", "texture": "straight", "length": "short", "styling_minutes": 5}),
    ("S04_low_maintenance_undercut", {"face": "oval", "skin": "w04", "body": "slim", "style": "casual", "goals": "Low maintenance with short sides", "occasion": None, "texture": "straight", "length": "short", "styling_minutes": 3}),
    ("S05_textured_finish_preference", {"face": "heart", "skin": "w01", "body": "slim", "style": "smart_casual", "goals": "Textured messy finish", "occasion": None, "texture": "wavy", "length": "short", "styling_minutes": 10}),
    ("S06_medium_retained_length", {"face": "diamond", "skin": "w03", "body": "athletic", "style": "smart_casual", "goals": "Retain length on top", "occasion": None, "texture": "wavy", "length": "medium", "styling_minutes": 8}),
    ("S07_curly_natural_pattern", {"face": "oval", "skin": "w05", "body": "broad", "style": "casual", "goals": "Work with natural curl pattern", "occasion": None, "texture": "curly", "length": "short", "styling_minutes": 12}),
    ("S08_coily_low_upkeep", {"face": "round", "skin": "w06", "body": "athletic", "style": "casual", "goals": "Minimal upkeep, curly texture", "occasion": None, "texture": "coily", "length": "short", "styling_minutes": 4}),
    ("S09_swept_back_classic", {"face": "rectangular", "skin": "w02", "body": "broad", "style": "professional", "goals": "Swept back formal office style", "occasion": "formal", "texture": "straight", "length": "medium", "styling_minutes": 10}),
    ("S10_preferred_excluded_look", {"face": "oval", "skin": "w02", "body": "slim", "style": "smart_casual", "goals": "Add texture", "occasion": None, "texture": "wavy", "length": "short", "styling_minutes": 8, "preferred": ("side_part",), "excluded": ("classic_pompadour",)}),
    ("S11_rectangular_lift_and_sides", {"face": "rectangular", "skin": "w03", "body": "broad", "style": "classic", "goals": "Height with short sides for work", "occasion": "office", "texture": "straight", "length": "short", "styling_minutes": 5}),
    ("S12_sparse_profile", {"face": "", "skin": "", "body": "", "style": "", "goals": None, "occasion": None, "texture": None, "length": None, "styling_minutes": None}),
)


def _scenario_context(spec):
    from app.domain.services.context_builder import ContextBuilder, RequestContext
    from app.domain.services.decision_context import KnowledgeMetadataSnapshot
    from app.domain.value_objects import AppearanceProfile

    legacy = AppearanceProfile(
        faceShape=spec.get("face", ""),
        skinTone=spec.get("skin", ""),
        bodyType=spec.get("body", ""),
        styleType=spec.get("style", ""),
        sourceRunId="r4b-pilot-run",
    )
    style_profile = {}
    if spec.get("texture"):
        style_profile["hair_texture"] = spec["texture"]
    if spec.get("length"):
        style_profile["hair_length_category"] = spec["length"]
    preferences = {}
    if spec.get("goals"):
        preferences["appearance_goals"] = spec["goals"]
    request_context = RequestContext(
        occasion=spec.get("occasion"),
        request_styling_minutes=spec.get("styling_minutes"),
    )
    return ContextBuilder.build(
        legacy_appearance=legacy,
        style_profile=style_profile or None,
        preferences=preferences or None,
        excluded_look_ids=spec.get("excluded", ()),
        preferred_look_ids=spec.get("preferred", ()),
        request_context=request_context,
        knowledge=KnowledgeMetadataSnapshot(),
    )


def _pilot_queries(spec):
    from app.domain.services.knowledge_resolver import KnowledgeQuery

    queries = [
        KnowledgeQuery(domain="hair", concept=concept, usage_purpose="internal_inspection")
        for concept in dict.fromkeys(_CANDIDATE_CONCEPTS.values())
    ]
    for candidate in spec.get("preferred", ()):
        queries.extend(KnowledgeQuery(domain="hair", rule_id=rule, usage_purpose="internal_inspection")
                       for rule, _claim, _finding in _PRACTICAL_HAIR_RULES.get(candidate, ()))
    if "box_braids" in spec:
        queries.append(KnowledgeQuery(domain="hair", concept="hair-box-braids", usage_purpose="internal_inspection"))
    return tuple(queries)


def _evaluate_pilot_scenario(context_result, docs, corpus_index, signals, queries):
    from app.application.hairstyle_consumer import evaluate_hairstyle_internal
    from app.infrastructure.external.knowledge import CatalogKnowledgeSource

    result = evaluate_hairstyle_internal(
        context_result,
        queries=queries,
        corpus_documents=docs,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
        knowledge_signals=signals,
        operational_source=CatalogKnowledgeSource(),
    )
    consumed_docs = sorted(
        {
            c["doc_id"]
            for s in (signals or {}).values()
            for c in s["contributions"]
        }
    )
    return {
        "documents": len(docs),
        "top": result.recommendation.top.name,
        "rankings": [
            {"id": r.id, "name": r.name, "score": r.matchScore, "reasons": list(r.reasons)}
            for r in [result.recommendation.top, *result.recommendation.alternatives]
        ],
        "consumed_docs": consumed_docs,
        "signals": {
            cid: {
                "score_delta": s["score_delta"],
                "capabilities": list(s["capabilities"]),
                "needs": list(s["needs"]),
                "contributions": [dict(c) for c in s["contributions"]],
            }
            for cid, s in (signals or {}).items()
        },
        "knowledge_trace": [
            {
                "requested": e.requested_knowledge,
                "resolved_identity": e.resolved_identity,
                "eligible": e.eligible,
                "eligibility_result": e.eligibility_result,
                "consumed_by_evaluator": e.consumed_by_evaluator,
            }
            for e in result.knowledge_result.trace
            if e.source == "ffo_corpus"
        ],
        "missing_information": list(result.knowledge_result.limitations),
        "unsupported_mappings": list(result.trace.unsupported_mappings),
        "confidence": result.recommendation.confidence if hasattr(result.recommendation, "confidence") else None,
    }


def run_hairstyle_pilot(root: Path) -> dict:
    from app.application.hairstyle_consumer import evaluate_hairstyle_internal
    from app.application.knowledge_resolution import resolve_domain_knowledge
    from app.domain.services.knowledge_resolver import KnowledgeQuery
    from app.infrastructure.external.knowledge import CatalogKnowledgeSource

    dev_environment()
    root = root.resolve()
    base, dev, docs, index, base_ids = merged(root)
    customer_boundary(root, base, dev, index, base_ids)
    auth_index = corpus.build_index(base)
    source = CatalogKnowledgeSource()
    scenarios = []

    for name, spec in _PILOT_SCENARIOS:
        context_result = _scenario_context(spec)
        queries = _pilot_queries(spec)
        auth_combined = resolve_domain_knowledge(
            context_result,
            decision_task="hairstyle_recommendation",
            domain="hair",
            queries=queries,
            corpus_documents=base,
            operational_source=source,
            isolated_inspection=True,
            usage_purpose="internal_inspection",
        )
        dev_combined = resolve_domain_knowledge(
            context_result,
            decision_task="hairstyle_recommendation",
            domain="hair",
            queries=queries,
            corpus_documents=docs,
            operational_source=source,
            isolated_inspection=True,
            usage_purpose="internal_inspection",
        )
        auth_signals = build_hairstyle_signals(auth_combined, auth_index)
        dev_signals = build_hairstyle_signals(dev_combined, index)
        a = _evaluate_pilot_scenario(context_result, base, auth_index, auth_signals, queries)
        b = _evaluate_pilot_scenario(context_result, docs, index, dev_signals, queries)
        a_consumed = any(e["consumed_by_evaluator"] for e in a["knowledge_trace"])
        b_consumed = any(e["consumed_by_evaluator"] for e in b["knowledge_trace"])
        ranking_changed = [r["id"] for r in a["rankings"]] != [r["id"] for r in b["rankings"]]
        score_changed = any(
            a["rankings"][i]["score"] != b["rankings"][i]["score"]
            for i in range(min(len(a["rankings"]), len(b["rankings"])))
        )
        matched_needs = {c["need"] for s in b["signals"].values() for c in s["contributions"] if c["weight"] > 0}
        needs = _context_needs(context_result.context)
        if b_consumed and ranking_changed and matched_needs:
            assessment = "improved"
        elif not b_consumed and not ranking_changed and not score_changed:
            assessment = "unchanged"
        elif b_consumed and not ranking_changed:
            assessment = "unchanged"
        else:
            assessment = "regressed"
        scenarios.append(
            {
                "scenario": name,
                "customer_context": spec,
                "candidates": [r["name"] for r in a["rankings"]],
                "detected_needs": sorted(needs),
                "matched_needs": sorted(matched_needs),
                "unmatched_needs": sorted(needs - matched_needs),
                "authoritative": a,
                "development_overlay": b,
                "consumed_by_evaluator": {"authoritative": a_consumed, "development_overlay": b_consumed},
                "ranking_changed": ranking_changed,
                "score_changed": score_changed,
                "assessment": assessment,
            }
        )

    negative = {}
    nc_ctx = _scenario_context(_PILOT_SCENARIOS[2][1])
    nc_queries = _pilot_queries(_PILOT_SCENARIOS[2][1])
    unauth_combined = resolve_domain_knowledge(
        nc_ctx,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=nc_queries,
        corpus_documents=docs,
        operational_source=source,
        isolated_inspection=False,
        usage_purpose="decision_evaluation",
    )
    unauth_signals = build_hairstyle_signals(unauth_combined, index)
    unauth_res = evaluate_hairstyle_internal(
        nc_ctx,
        queries=nc_queries,
        corpus_documents=docs,
        isolated_inspection=False,
        usage_purpose="decision_evaluation",
        operational_source=source,
        knowledge_signals=unauth_signals,
    )
    negative["unauthorized_purpose_no_signals"] = {
        "signals": len(unauth_signals),
        "consumed_by_evaluator": any(e.consumed_by_evaluator for e in unauth_res.knowledge_result.trace if e.source == "ffo_corpus"),
        "top": unauth_res.recommendation.top.name,
    }
    irrelevant_queries = (
        KnowledgeQuery(domain="hair", concept="hair-box-braids", usage_purpose="internal_inspection"),
        KnowledgeQuery(domain="color", concept="color-chocolate-brown", usage_purpose="internal_inspection"),
    )
    irr_combined = resolve_domain_knowledge(
        nc_ctx,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=irrelevant_queries,
        corpus_documents=docs,
        operational_source=source,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
    )
    irr_signals = build_hairstyle_signals(irr_combined, index)
    irr_res = evaluate_hairstyle_internal(
        nc_ctx,
        queries=irrelevant_queries,
        corpus_documents=docs,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
        operational_source=source,
        knowledge_signals=irr_signals,
    )
    negative["irrelevant_queries_no_signals"] = {
        "signals": len(irr_signals),
        "consumed_by_evaluator": any(e.consumed_by_evaluator for e in irr_res.knowledge_result.trace if e.source == "ffo_corpus"),
        "top": irr_res.recommendation.top.name,
    }
    import copy
    bogus_doc = copy.deepcopy(index["by_canonical"][("term", "hair-textured-quiff")])
    bogus_doc["doc_id"] = "term-hair-unsupported-negative-control"
    bogus_doc["canonical_id"] = "hair-unsupported-negative-control"
    bogus_doc["claims"][0]["claim_id"] = "unsupported-control"
    bogus_doc["claims"][0]["support"] = "unknown"
    bogus_doc["claims"][0]["evidence"] = []
    bogus_doc["claims"][0]["uncertainty"] = "no evidence; negative control"
    bogus_doc["provenance"]["source"] = "negative-control"
    bogus_docs = [*docs, bogus_doc]
    bogus_index = corpus.build_index(bogus_docs)
    bogus_queries = (KnowledgeQuery(domain="hair", concept="hair-unsupported-negative-control", usage_purpose="internal_inspection"),)
    bogus_combined = resolve_domain_knowledge(
        nc_ctx,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=bogus_queries,
        corpus_documents=bogus_docs,
        operational_source=source,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
    )
    negative["unsupported_claim_ignored"] = {
        "signals": len(build_hairstyle_signals(bogus_combined, bogus_index)),
        "consumed_by_evaluator": any(e.consumed_by_evaluator for e in bogus_combined.knowledge_result.trace if e.source == "ffo_corpus"),
    }

    return {
        "base_documents": len(base),
        "overlay_documents": len(dev),
        "merged_documents": len(docs),
        "customer_index_authoritative": len(corpus.customer_canonical_index(auth_index)["by_canonical"]),
        "customer_index_combined": len(corpus.customer_canonical_index(index)["by_canonical"]),
        "scenarios": scenarios,
        "negative_controls": negative,
    }


def cmd_pilot(args):
    root = Path(args.root).resolve()
    with knowledge_context(root):
        print(json.dumps(run_hairstyle_pilot(root), indent=2))


def run_fashion_consumption_pilot(root: Path) -> dict:
    """Compare the shared Module 4 fashion evaluator with active dev drafts."""
    from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
    from app.application.grooming_evaluation import evaluate_grooming_intelligence_internal
    from app.domain.services.context_builder import ContextBuilder
    from app.domain.services.decision_context import RequestContext
    from app.domain.services.fashion_evaluation import FashionCandidateInput
    from app.domain.services.outfit_evaluation import OutfitComponentInput
    from app.domain.services.knowledge_resolver import KnowledgeQuery

    dev_environment()
    root = root.resolve()
    base, overlay, docs, index, base_ids = merged(root)
    customer_boundary(root, base, overlay, index, base_ids)

    def context(occasion, preferences):
        return ContextBuilder.build(
            preferences=preferences,
            request_context=RequestContext(occasion=occasion),
        )

    formula_rules = (
        "rule-k11-occasion-lifestyle-practical",
        "rule-ke10-u1-layering-order",
        "rule-ke11-u1-aesthetic-coherence",
        "rule-ke12-u1-dress-code-hierarchy",
    )
    scenarios = (
        (
            "office_classic",
            "office",
            {
                "explicit_style_preferences": {
                    "preferredColors": ["navy"],
                    "dislikedColors": ["red"],
                    "preferredAesthetics": ["classic"],
                    "excludedGarmentCategories": ["leather jacket"],
                },
                "practical_restrictions": "walking commute",
            },
            "everyday-separates",
            "classic",
        ),
        (
            "weekend_minimal",
            "casual",
            {
                "explicit_style_preferences": {
                    "preferredColors": ["burgundy"],
                    "dislikedColors": ["beige"],
                    "preferredAesthetics": ["minimal"],
                    "excludedGarmentCategories": ["leather jacket"],
                },
                "practical_restrictions": "walking commute",
            },
            "relaxed-casual",
            "minimal",
        ),
    )

    def candidates(occasion, formula_id, aesthetic):
        return (
            FashionCandidateInput(
                candidate_id=f"{occasion}-navy-color",
                fashion_category="color_palette",
                color="navy",
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-color-pair",
                fashion_category="color_palette",
                colors=("burgundy", "beige"),
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-shirt",
                fashion_category="garment",
                subcategory="shirt",
                knowledge_concept_queries=("shirt",),
                occasion=occasion,
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-excluded-leather-jacket",
                fashion_category="garment",
                category="leather jacket",
                subcategory="Leather Jacket",
                knowledge_concept_queries=("leather-jacket",),
                occasion=occasion,
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-chelsea-boots",
                fashion_category="footwear",
                subcategory="Chelsea Boots",
                knowledge_concept_queries=("chelsea-boots",),
                occasion=occasion,
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-belt",
                fashion_category="accessory",
                subcategory="Leather Belt",
                knowledge_concept_queries=("leather-belt",),
                bottom_concept="trousers",
                occasion=occasion,
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-outfit",
                fashion_category="outfit",
                requested_formula_id=formula_id,
                knowledge_rule_ids=formula_rules,
                occasion=occasion,
                aesthetic=aesthetic,
                outfit_components=(
                    OutfitComponentInput(component_id="top", slot="top", subcategory="shirt", color="navy"),
                    OutfitComponentInput(component_id="bottom", slot="bottom", subcategory="trousers", color="tan"),
                    OutfitComponentInput(component_id="footwear", slot="footwear", subcategory="Chelsea Boots"),
                    OutfitComponentInput(component_id="accessory", slot="accessories", subcategory="Leather Belt"),
                ),
            ),
            FashionCandidateInput(
                candidate_id=f"{occasion}-aesthetic",
                fashion_category="aesthetic",
                aesthetic=aesthetic,
                occasion=occasion,
            ),
        )

    def evaluation_summary(result, corpus_index):
        out = []
        for evaluation in result.evaluations:
            dimensions = list(evaluation.as_dimension_map().values())
            if evaluation.request_occasion_suitability is not None:
                dimensions.append(evaluation.request_occasion_suitability)
            for name in (
                "color_evaluation", "garment_evaluation", "footwear_evaluation",
                "accessory_evaluation", "outfit_evaluation", "aesthetic_evaluation",
            ):
                nested = getattr(evaluation, name)
                if nested is not None:
                    dimensions.extend(
                        value for value in vars(nested).values()
                        if hasattr(value, "consumed_knowledge_fields")
                    )
            fields = sorted({
                field for dim in dimensions
                for field in getattr(dim, "consumed_knowledge_fields", ())
            })
            consumed_ids = sorted({
                doc_id for field in fields
                for doc_id in corpus_index["by_id"]
                if field == doc_id or field.startswith(f"{doc_id}.")
            })
            out.append({
                "candidate_id": evaluation.candidate_id,
                "category": evaluation.fashion_category,
                "customer_eligible": evaluation.customer_eligible,
                "dimensions": {
                    dim.dimension: {"status": dim.status, "reasons": list(dim.reasons)}
                    for dim in dimensions
                },
                "consumed_fields": fields,
                "consumed_doc_ids": consumed_ids,
            })
        return out

    fashion_scenarios = []
    for name, occasion, preferences, formula_id, aesthetic in scenarios:
        ctx = context(occasion, preferences)
        scenario_results = []
        for label, corpus_docs, corpus_index in (
            ("authoritative", base, corpus.build_index(base)),
            ("development", docs, index),
        ):
            result = evaluate_fashion_candidates_internal(
                ctx,
                candidates(occasion, formula_id, aesthetic),
                corpus_documents=corpus_docs,
                isolated_inspection=True,
                usage_purpose="internal_inspection",
            )
            scenario_results.append({
                "corpus": label,
                "candidates": evaluation_summary(result, corpus_index),
                "retrieved": [
                    {
                        "domain": trace.domain,
                        "identity": trace.resolved_identity,
                        "resolved": trace.resolved,
                        "eligible": trace.eligible,
                        "customer_eligible": False,
                        "reason": trace.eligibility_result,
                    }
                    for trace in result.knowledge_trace_entries
                    if trace.source == "ffo_corpus"
                ],
                "limitations": list(result.limitations),
            })
        base_candidates = {item["candidate_id"]: item for item in scenario_results[0]["candidates"]}
        dev_candidates = {item["candidate_id"]: item for item in scenario_results[1]["candidates"]}
        deltas = []
        for candidate_id in base_candidates.keys() | dev_candidates.keys():
            before = base_candidates.get(candidate_id)
            after = dev_candidates.get(candidate_id)
            before_dims = {name: value["status"] for name, value in (before or {}).get("dimensions", {}).items()}
            after_dims = {name: value["status"] for name, value in (after or {}).get("dimensions", {}).items()}
            changed = sorted(name for name in before_dims.keys() | after_dims.keys() if before_dims.get(name) != after_dims.get(name))
            deltas.append({
                "candidate_id": candidate_id,
                "changed_dimensions": changed,
                "newly_consumed_doc_ids": sorted(set((after or {}).get("consumed_doc_ids", ())) - set((before or {}).get("consumed_doc_ids", ()))),
                "ranking": "not produced by this evaluator",
            })
        fashion_scenarios.append({
            "scenario": name,
            "user_context": {"occasion": occasion, "preferences": preferences, "face_and_skin": "unknown"},
            "formula_id": formula_id,
            "outcome_deltas": deltas,
            "authoritative": scenario_results[0],
            "development": scenario_results[1],
        })

    grooming_scenarios = []
    for name, profile in (
        ("declared_short_even_beard", {
            "beard_present": True, "current_beard_style_id": "classic_stubble",
            "beard_density": "medium", "beard_length_category": "short",
            "beard_length_cm": 1.2, "beard_coverage_pattern": "even",
            "beard_growth_direction": "downward",
        }),
        ("beard_profile_missing", {}),
    ):
        ctx = ContextBuilder.build(style_profile=profile or None)
        compared = []
        for label, corpus_docs in (("authoritative", base), ("development", docs)):
            result = evaluate_grooming_intelligence_internal(
                ctx,
                corpus_documents=corpus_docs,
                isolated_inspection=True,
                usage_purpose="internal_inspection",
            )
            first = result.candidate_evaluations[0]
            compared.append({
                "corpus": label,
                "candidate": first.candidate_id,
                "customer_eligible": first.customer_eligible,
                "dimensions": {d.dimension: d.status for d in first.dimensions},
                "consumed_fields": sorted({
                    field for candidate in result.candidate_evaluations
                    for dimension in candidate.dimensions
                    for field in dimension.consumed_knowledge_fields
                }),
                "score_ranking_explanation_influence": [
                    result.score_influence, result.ranking_influence, result.explanation_influence,
                ],
                "limitations": list(result.limitations),
            })
        grooming_scenarios.append({"scenario": name, "user_profile": profile, "authoritative": compared[0], "development": compared[1]})

    held_ids = (
        "rel-ke9c-u1-backpack-contrasts-messenger",
        "rel-ke11-u1-indian-vs-western-tailoring",
    )
    return {
        "base_documents": len(base),
        "overlay_documents": len(overlay),
        "merged_documents": len(docs),
        "customer_boundary_unchanged": True,
        "face_queries": 0,
        "held_ids_present": [doc_id for doc_id in held_ids if doc_id in index["by_id"]],
        "trend_queries": 0,
        "fashion_scenarios": fashion_scenarios,
        "grooming_scenarios": grooming_scenarios,
    }


def cmd_fashion_consumption_pilot(args):
    root = Path(args.root).resolve()
    with knowledge_context(root):
        print(json.dumps(run_fashion_consumption_pilot(root), indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Development-only FFO knowledge overlay")
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    p = sub.add_parser("import-batch"); p.add_argument("--batch", required=True); p.add_argument("--supersedes", action="append"); p.set_defaults(fn=cmd_import_batch)
    sub.add_parser("archive-build").set_defaults(fn=cmd_archive_build)
    sub.add_parser("archive-verify").set_defaults(fn=cmd_archive_verify)
    sub.add_parser("verify").set_defaults(fn=cmd_verify)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    sub.add_parser("compare").set_defaults(fn=cmd_compare)
    sub.add_parser("pilot").set_defaults(fn=cmd_pilot)
    sub.add_parser("fashion-consumption-pilot").set_defaults(fn=cmd_fashion_consumption_pilot)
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
    p.add_argument("--mode", choices=("fixture", "dev-knowledge", "dev-operational"), default="fixture")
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
