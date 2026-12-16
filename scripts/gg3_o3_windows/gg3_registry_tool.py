"""GG3-O3 byte-safe registry/grant canonicalization and verification helper.

No secrets. No privileged changes. Uses existing stdlib only.
"""
from __future__ import annotations

import argparse, csv, hashlib, json
from pathlib import Path

DOMAIN = b"Fansivibe GG3-O2 registry\x00"
SHA256_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_bytes(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def scope_rows(csv_path):
    rows = read_csv(csv_path)
    need = {"domain", "sheet", "record_class", "operation", "doc_type", "entity_kind", "doc_id"}
    scopes = []
    for i, r in enumerate(rows, 2):
        miss = need - set(r.keys())
        if miss:
            raise SystemExit(f"scope csv missing columns: {sorted(miss)}")
        s = {k: (r.get(k) or "").strip() for k in ["domain", "sheet", "record_class", "operation", "doc_type", "entity_kind", "doc_id"]}
        for k in ["domain", "sheet", "record_class", "operation", "doc_type", "entity_kind", "doc_id"]:
            if not s[k]:
                raise SystemExit(f"scope row {i} missing {k}")
        scopes.append(s)
    ids = [s["doc_id"] for s in scopes]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate scope doc_id")
    return scopes


def build_grant(cfg, scopes, allocations=()):
    g = cfg["grant"]
    return {
        "allocations": list(allocations),
        "authority": cfg["steward_sid"],
        "base_digest": g["base_digest"],
        "decision_ref": g["decision_ref"],
        "exclusions": g.get("exclusions", ["review", "publish", "eligibility", "release", "schema-expansion"]),
        "format": "gg3-o2-update-grant/1",
        "grant_id": g["grant_id"],
        "grant_revision": int(g["grant_revision"]),
        "operator": cfg["operator_sid"],
        "registry_id": cfg["registry_id"],
        "registry_revision": int(cfg["registry_revision"]),
        "revocation_ref": g["revocation_ref"],
        "revoked": False,
        "root": cfg["root"],
        "scopes": scopes,
        "valid_from": g["valid_from"],
        "valid_until": g["valid_until"],
    }


def build_body(cfg, scopes, allocations=()):
    return {
        "format": "gg3-o2-operational-registry/1",
        "grants": [build_grant(cfg, scopes, allocations)],
        "id": cfg["registry_id"],
        "revision": int(cfg["registry_revision"]),
        "root": cfg["root"],
        "selection": [],
        "steward": cfg["steward_sid"],
        "supersession": [],
    }


def allocation_rows(cfg, scopes, path):
    rows = load_json(path)
    if not isinstance(rows, list):
        raise SystemExit("allocation manifest must be a JSON list")
    by_id = {s["doc_id"]: s for s in scopes}
    seen = set()
    out = []
    for r in rows:
        doc_id = r.get("doc_id")
        if doc_id not in by_id or doc_id in seen:
            raise SystemExit(f"allocation manifest doc_id missing from scope or duplicated: {doc_id}")
        seen.add(doc_id)
        s = by_id[doc_id]
        if s["operation"] != "create":
            raise SystemExit(f"allocation on non-create scope: {doc_id}")
        values = {
            "scope": {k: s[k] for k in ("domain", "sheet", "record_class", "operation", "doc_type", "entity_kind", "doc_id")},
            "proposed_label": r.get("proposed_label"),
            "canonical_id": r.get("canonical_id"),
            "name": r.get("name"),
            "aliases": list(r.get("aliases") or []),
            "status": r.get("status", "reserved"),
            "parent": r.get("parent"),
            "family": r.get("family"),
            "hair_profile_json": r.get("hair_profile_json"),
        }
        if r.get("scope") is not None and {k: r["scope"].get(k) for k in values["scope"]} != values["scope"]:
            raise SystemExit(f"allocation scope differs from scope CSV: {doc_id}")
        for key in ("proposed_label", "name"):
            if not values[key]:
                raise SystemExit(f"allocation manifest missing {key}: {doc_id}")
        if s["doc_type"] == "term":
            for key in ("canonical_id", "family", "hair_profile_json"):
                if not values[key]:
                    raise SystemExit(f"allocation manifest missing {key}: {doc_id}")
        elif any(values[key] is not None for key in ("canonical_id", "parent", "family", "hair_profile_json")):
            raise SystemExit(f"non-term allocation carries hairstyle fields: {doc_id}")
        out.append(values)
    if seen != set(by_id):
        raise SystemExit(f"allocation manifest must cover every create scope: missing {sorted(set(by_id) - seen)}")
    return out


def validate_scope(scopes, expected_count=21, kind="update"):
    if len(scopes) != expected_count:
        raise SystemExit(f"expected {expected_count} scope rows, got {len(scopes)}")
    term = ("KE6", "02_Hairstyles", "term", kind, "term", "hair")
    rule = ("KE6", "13_Rules", "rule", kind, "rule", "hair")
    for s in scopes:
        shape = (s["domain"], s["sheet"], s["record_class"], s["operation"], s["doc_type"], s["entity_kind"])
        if shape == term and s["doc_id"].startswith("term-hair-"):
            continue
        if kind == "create" and shape == rule and s["doc_id"].startswith("rule-hairstyle-"):
            continue
        raise SystemExit(f"scope row outside approved KE6 {kind} shape: {s.get('doc_id')}")


def verify_signature(packet, modulus_hex):
    body = packet["body"]
    sig = bytes.fromhex(packet["signature"])
    n = int(modulus_hex, 16)
    width = (n.bit_length() + 7) // 8
    if len(sig) != width:
        raise SystemExit("signature length mismatch")
    number = int.from_bytes(sig, "big")
    if number >= n:
        raise SystemExit("signature out of range")
    expected_hash = hashlib.sha256(DOMAIN + canon(body)).digest()
    expected = b"\x00\x01" + b"\xff" * (width - len(SHA256_INFO + expected_hash) - 3) + b"\x00" + SHA256_INFO + expected_hash
    actual = pow(number, 65537, n).to_bytes(width, "big")
    if actual != expected:
        raise SystemExit("signature verification failed")
    return True


def cmd_build(args):
    cfg = load_json(args.config)
    scopes = scope_rows(args.scope_csv)
    validate_scope(scopes, args.expect_scope_count, args.kind)
    if args.expect_base_digest and cfg["grant"]["base_digest"] != args.expect_base_digest:
        raise SystemExit("base_digest mismatch")
    allocations = allocation_rows(cfg, scopes, args.allocation_json) if args.allocation_json else []
    if args.kind == "create" and not allocations:
        raise SystemExit("create scope requires an allocation manifest")
    if args.kind == "update" and allocations:
        raise SystemExit("update scope cannot carry allocations")
    body = build_body(cfg, scopes, allocations)
    write_bytes(args.out_body, canon(body))
    meta = {"body_sha256": sha256(canon(body)), "scope_count": len(scopes), "allocation_count": len(allocations), "grant_id": cfg["grant"]["grant_id"], "registry_id": cfg["registry_id"]}
    Path(args.out_meta).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta))


def cmd_packet(args):
    body = json.loads(Path(args.body).read_bytes())
    sig = Path(args.signature).read_bytes()
    if len(sig) in (256, 384, 512):
        sig_hex = sig.hex()
    else:
        sig_hex = sig.decode("ascii").strip().lower().removeprefix("0x")
    packet = {"body": body, "signature": sig_hex}
    data = canon(packet)
    json.loads(data)
    write_bytes(args.out, data)
    print(json.dumps({"packet_sha256": sha256(data), "signature_hex_len": len(sig_hex)}))


def cmd_verify(args):
    packet = json.loads(Path(args.packet).read_bytes())
    cfg = load_json(args.config) if args.config else {}
    modulus = args.modulus_hex or cfg.get("rsa_modulus_hex") or cfg.get("StewardRsaModulusHex")
    if not modulus:
        raise SystemExit("modulus required")
    verify_signature(packet, modulus)
    body = packet["body"]
    grants = body.get("grants") or []
    if args.expect_grant_id:
        matching = [g for g in grants if g.get("grant_id") == args.expect_grant_id]
        if len(matching) != 1:
            raise SystemExit("expected exactly one grant matching expect_grant_id")
        grant = matching[0]
    elif len(grants) == 1:
        grant = grants[0]
    else:
        raise SystemExit("packet has multiple grants; --expect-grant-id is required to select one")
    scopes = grant.get("scopes") or []
    if args.expect_scope_count is not None:
        validate_scope(scopes, args.expect_scope_count, args.kind)
    if args.kind == "create":
        allocated = {a.get("scope", {}).get("doc_id") for a in grant.get("allocations") or []}
        if not allocated or allocated != {s["doc_id"] for s in scopes}:
            raise SystemExit("create packet allocations do not exactly cover the scopes")
    elif grant.get("allocations"):
        raise SystemExit("update packet must not carry allocations")
    if args.expect_scope_csv:
        expected = scope_rows(args.expect_scope_csv)
        if [{k:s[k] for k in ["domain","sheet","record_class","operation","doc_type","entity_kind","doc_id"]} for s in expected] != scopes:
            raise SystemExit("scope CSV does not match packet scopes")
    checks = {
        "expect_root": ("root", args.expect_root),
        "expect_registry_id": ("id", args.expect_registry_id),
        "expect_revision": ("revision", args.expect_revision),
    }
    for label,(key,val) in checks.items():
        if val is not None and body.get(key) != val:
            raise SystemExit(f"{label} mismatch")
    if args.expect_grant_id is not None and grant.get("grant_id") != args.expect_grant_id:
        raise SystemExit("expect_grant_id mismatch")
    if args.expect_base_digest is not None and grant.get("base_digest") != args.expect_base_digest:
        raise SystemExit("expect_base_digest mismatch")
    print(json.dumps({"ok": True, "registry_id": body.get("id"), "revision": body.get("revision"), "grant_id": grant.get("grant_id"), "scope_count": len(scopes), "root": body.get("root")}))


def cmd_fixture_sign(args):
    # TEST ONLY. Uses disposable private exponent from explicit local fixture file. NOT real steward signing.
    fx = load_json(args.fixture)
    body = json.loads(Path(args.body).read_bytes())
    n = int(fx["modulus_hex"], 16)
    d = int(fx["private_exponent_hex"], 16)
    width = (n.bit_length() + 7) // 8
    h = hashlib.sha256(DOMAIN + canon(body)).digest()
    padded = b"\x00\x01" + b"\xff" * (width - len(SHA256_INFO + h) - 3) + b"\x00" + SHA256_INFO + h
    sig = pow(int.from_bytes(padded, "big"), d, n).to_bytes(width, "big")
    Path(args.out_signature).write_bytes(sig)
    print(json.dumps({"fixture_signed": True, "signature_sha256": sha256(sig), "warning": "FIXTURE ONLY - NOT REAL STEWARD SIGNING"}))


def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    b = s.add_parser("build-body")
    b.add_argument("--config", required=True)
    b.add_argument("--scope-csv", required=True)
    b.add_argument("--out-body", required=True)
    b.add_argument("--out-meta", required=True)
    b.add_argument("--expect-scope-count", type=int, default=21)
    b.add_argument("--kind", choices=["update", "create"], default="update")
    b.add_argument("--allocation-json")
    b.add_argument("--expect-base-digest")
    b.set_defaults(fn=cmd_build)
    b = s.add_parser("make-packet")
    b.add_argument("--body", required=True)
    b.add_argument("--signature", required=True)
    b.add_argument("--out", required=True)
    b.set_defaults(fn=cmd_packet)
    b = s.add_parser("verify")
    b.add_argument("--packet", required=True)
    b.add_argument("--config")
    b.add_argument("--modulus-hex")
    b.add_argument("--expect-root")
    b.add_argument("--expect-registry-id")
    b.add_argument("--expect-revision", type=int)
    b.add_argument("--expect-grant-id")
    b.add_argument("--expect-base-digest")
    b.add_argument("--expect-scope-count", type=int)
    b.add_argument("--kind", choices=["update", "create"], default="update")
    b.add_argument("--expect-scope-csv")
    b.set_defaults(fn=cmd_verify)
    b = s.add_parser("fixture-sign")
    b.add_argument("--body", required=True)
    b.add_argument("--fixture", required=True)
    b.add_argument("--out-signature", required=True)
    b.set_defaults(fn=cmd_fixture_sign)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
