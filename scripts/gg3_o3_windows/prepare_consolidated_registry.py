"""Merge the live KE6 registry with the approved 39-create grant.

Reads the installed signed registry packet (or a verified unsigned body), keeps
every existing grant, advances the registry revision, adds one mixed
term+rule create grant, and installs the three live parent pins. This does not
sign or install anything. The steward signs the canonical body afterwards with
the existing signing procedure.
"""
from __future__ import annotations

import argparse, copy, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gg3_registry_tool as tool

BASE = Path(r"C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\docs\validation\knowledge_expansion\ke6")
CONSOLIDATED = BASE / "bulk_completed" / "consolidated"
LIVE_PACKET = Path(r"C:\ProgramData\Fansivibe\KnowledgeIngestion\registry\ke6_hair_staging.registry.json")
PUBLIC_CONFIG = Path(r"C:\ProgramData\Fansivibe\gg3o3_prep\signing\config.normalized.json")
LIVE_BATCH = "32b8540801c5d2935ceddc16450bded6784c3b14a7935369b46502765eb44b31"


def need(condition, message):
    if not condition:
        raise SystemExit(message)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-packet", default=str(LIVE_PACKET))
    p.add_argument("--base-body")
    p.add_argument("--public-config", default=str(PUBLIC_CONFIG))
    p.add_argument("--modulus-hex")
    p.add_argument("--scope-csv", default=str(CONSOLIDATED / "KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv"))
    p.add_argument("--allocations", default=str(CONSOLIDATED / "KE6_CONSOLIDATED_FULL_ALLOCATIONS.json"))
    p.add_argument("--pins", default=str(CONSOLIDATED / "KE6_CONSOLIDATED_FULL_SELECTION_PINS.json"))
    p.add_argument("--out", default=str(CONSOLIDATED / "KE6_REGISTRY_R3_CONSOLIDATED_UNSIGNED.json"))
    p.add_argument("--out-meta", default=str(CONSOLIDATED / "KE6_REGISTRY_R3_CONSOLIDATED_UNSIGNED.meta.json"))
    p.add_argument("--decision-ref", default="DEC-046-PENDING")
    p.add_argument("--grant-id", default="KE6-HAIR-STAGING-CREATE-B3-G1")
    p.add_argument("--revocation-ref", default="REV-KE6-HAIR-STAGING-CREATE-B3-G1")
    p.add_argument("--registry-revision", type=int, default=3)
    p.add_argument("--expected-base-revision", type=int, default=2)
    p.add_argument("--require-final-decision", action="store_true")
    p.add_argument("--allow-unsigned-base", action="store_true")
    a = p.parse_args()

    need(a.registry_revision > a.expected_base_revision, "registry revision must advance")
    need(not a.require_final_decision or "PENDING" not in a.decision_ref, "approved decision reference required")
    if a.base_body:
        body = load(a.base_body)
        base_sha = tool.sha256(Path(a.base_body).read_bytes())
    else:
        packet = load(a.base_packet)
        modulus = a.modulus_hex
        if not modulus:
            cfg = load(a.public_config)
            modulus = cfg.get("rsa_modulus_hex")
        need(modulus, "public modulus required to verify the live packet")
        try:
            tool.verify_signature(packet, modulus)
        except SystemExit as exc:
            raise SystemExit(f"base packet signature failed: {exc}")
        body = packet["body"]
        base_sha = tool.sha256(Path(a.base_packet).read_bytes())

    need(body.get("format") == "gg3-o2-operational-registry/1", "unexpected base registry format")
    need(body.get("revision") == a.expected_base_revision, f"base registry must be revision {a.expected_base_revision}")
    need(body.get("grants") and isinstance(body["grants"], list), "base registry has no grants")
    need(not body.get("selection"), "base registry already has selection pins; stop for review")
    need(not body.get("supersession"), "base registry has supersession entries; stop for review")
    if a.base_body:
        need(a.allow_unsigned_base, "use --base-packet for live verification; --allow-unsigned-base only for a reviewed draft")

    grants = []
    seen = set()
    for entry in body["grants"]:
        need(entry.get("registry_revision") == a.expected_base_revision, "base grant revision mismatch")
        need(entry.get("grant_id") not in seen, f"duplicate base grant: {entry.get('grant_id')}")
        seen.add(entry["grant_id"])
        need("PENDING" not in str(entry.get("decision_ref", "")), f"base contains a pending grant: {entry.get('grant_id')}")
        grants.append(copy.deepcopy(entry))
    need(a.grant_id not in seen, f"new grant already present: {a.grant_id}")

    scopes = tool.scope_rows(a.scope_csv)
    tool.validate_scope(scopes, len(scopes), "create")
    need(len(scopes) == 39, f"expected 39 scopes, got {len(scopes)}")
    allocations = tool.allocation_rows({}, scopes, a.allocations)
    need(len(allocations) == 39, f"expected 39 allocations, got {len(allocations)}")
    need({x["scope"]["doc_id"] for x in allocations} == {s["doc_id"] for s in scopes}, "allocation coverage mismatch")

    pins = load(a.pins)
    need(isinstance(pins, list) and len(pins) == 3, "expected exactly three live selection pins")
    need(len({p["doc_id"] for p in pins}) == 3, "duplicate selection pin")
    need(all(isinstance(p.get(k), str) and p[k] for p in pins for k in ("batch", "doc_id", "digest")), "incomplete selection pin")
    need(len({p["batch"] for p in pins}) == 1, "selection pins must share one batch")

    reference = next((g for g in grants if g.get("grant_id") == "KE6-HAIR-STAGING-CREATE-G1"), grants[0])
    for entry in grants:
        need(entry.get("root") == body.get("root"), "base grant root mismatch")
        need(entry.get("registry_id") == body.get("id"), "base grant registry id mismatch")
        need(entry.get("authority") == body.get("steward"), "base grant authority mismatch")
        entry["registry_revision"] = a.registry_revision
    need(reference.get("base_digest") == "e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30", "base digest mismatch")
    need(reference.get("valid_from") and reference.get("valid_until"), "base grant validity missing")

    new_grant = {
        "allocations": allocations,
        "authority": body["steward"],
        "base_digest": reference["base_digest"],
        "decision_ref": a.decision_ref,
        "exclusions": list(reference.get("exclusions") or ["review", "publish", "eligibility", "release", "schema-expansion"]),
        "format": "gg3-o2-update-grant/1",
        "grant_id": a.grant_id,
        "grant_revision": 1,
        "operator": reference.get("operator"),
        "registry_id": body["id"],
        "registry_revision": a.registry_revision,
        "revocation_ref": a.revocation_ref,
        "revoked": False,
        "root": body["root"],
        "scopes": scopes,
        "valid_from": reference["valid_from"],
        "valid_until": reference["valid_until"],
    }
    need(new_grant["operator"], "base grant operator missing")

    merged = {
        "format": body["format"],
        "grants": [*grants, new_grant],
        "id": body["id"],
        "revision": a.registry_revision,
        "root": body["root"],
        "selection": pins,
        "steward": body["steward"],
        "supersession": [],
    }
    data = tool.canon(merged)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    meta = {
        "body_sha256": tool.sha256(data),
        "base_sha256": base_sha,
        "revision": a.registry_revision,
        "selection_pins": len(pins),
        "selection_batch": pins[0]["batch"],
        "new_grant": {
            "grant_id": a.grant_id,
            "decision_ref": a.decision_ref,
            "scopes": len(scopes),
            "allocations": len(allocations),
            "terms": sum(1 for s in scopes if s["doc_type"] == "term"),
            "rules": sum(1 for s in scopes if s["doc_type"] == "rule"),
        },
        "grants": [
            {"grant_id": g["grant_id"], "registry_revision": g["registry_revision"],
             "scopes": len(g.get("scopes") or []), "allocations": len(g.get("allocations") or [])}
            for g in merged["grants"]
        ],
        "note": "Unsigned canonical body. Steward signs after approval; existing grants and batches are preserved.",
    }
    Path(a.out_meta).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
