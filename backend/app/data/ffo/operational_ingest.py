"""Update-only launcher behind an installed, authenticated Windows broker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from app.data.ffo import corpus, excel_import as xi, protected_staging as ps, staging_governance as gg


REGISTRY_FORMAT = "gg3-o2-operational-registry/1"
COMMIT_FORMAT = "gg3-o2-operational-commit/1"
MANIFEST_FORMAT = "gg3-o2-operational-manifest/1"
SID = re.compile(r"S-1-(?:\d+-)*\d+\Z")
# DER DigestInfo prefix for SHA-256 (PKCS#1 v1.5).
SHA256_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


@dataclass(frozen=True)
class Installation:
    registry: Path
    root: Path
    registry_id: str
    revision: int
    steward_sid: str
    writer_sid: str
    operators: tuple[str, ...]
    modulus: int
    receipt_key: bytes

    def verify_paths(self):
        if (not self.registry.is_file() or not self.root.is_dir()
                or self.registry.resolve() != self.registry or self.root.resolve() != self.root
                or self.root in self.registry.parents or self.registry.parent == self.root
                or self.root == xi.ROOT or self.root in xi.ROOT.parents or xi.ROOT in self.root.parents
                or xi.ROOT in self.registry.parents or len(self.receipt_key) < 32
                or not self.registry_id or type(self.revision) is not int or self.revision < 1
                or not self.operators or len(set(self.operators)) != len(self.operators)
                or self.writer_sid in self.operators or self.steward_sid == self.writer_sid
                or any(not SID.fullmatch(sid) for sid in (self.steward_sid, self.writer_sid, *self.operators))
                or self.modulus.bit_length() not in (2048, 3072, 4096) or self.modulus % 2 != 1):
            raise gg.GovernanceError("invalid protected operational installation")


def _load_registry(installation):
    installation.verify_paths()
    raw = installation.registry.read_bytes()
    if len(raw) > 2_000_000:
        raise gg.GovernanceError("operational registry exceeds limit")
    packet = json.loads(raw)
    body = packet["body"]
    signature = bytes.fromhex(packet["signature"])
    width = installation.modulus.bit_length() // 8
    number = int.from_bytes(signature, "big")
    if len(signature) != width or number >= installation.modulus or raw != gg.encode(packet):
        raise gg.GovernanceError("invalid signed registry encoding")
    hashed = SHA256_INFO + sha256(b"Fansivibe GG3-O2 registry\x00" + gg.encode(body)).digest()
    expected = b"\x00\x01" + b"\xff" * (width - len(hashed) - 3) + b"\x00" + hashed
    actual = pow(number, 65537, installation.modulus).to_bytes(width, "big")
    if not hmac.compare_digest(actual, expected):
        raise gg.GovernanceError("steward registry signature failed")
    if (set(body) != {"format", "id", "revision", "steward", "root", "grants", "selection", "supersession"}
            or body["format"] != REGISTRY_FORMAT or body["id"] != installation.registry_id
            or type(body["revision"]) is not int or body["revision"] != installation.revision
            or body["steward"] != installation.steward_sid or body["root"] != str(installation.root)):
        raise gg.GovernanceError("signed registry differs from installation pins")
    return body, gg.digest(raw)


def _authority(installation, registry, binding, operator, requested_grant, selected, base):
    grants = {}
    for entry in registry["grants"]:
        grant = ps._grant(entry)
        if (grant.grant_id in grants or grant.registry_id != installation.registry_id
                or grant.registry_revision != installation.revision or grant.authority != installation.steward_sid
                or grant.root != str(installation.root) or grant.allocations):
            raise gg.GovernanceError("grant outside installed update-only registry")
        grants[grant.grant_id] = grant
    grant = grants.get(requested_grant)
    if grant is None:
        raise gg.GovernanceError("requested update grant is missing")
    result = gg.OperationalUpdateAuthority(installation.registry_id, installation.steward_sid, operator,
                                           installation.root, grant, selected, binding)
    result.verify(base["manifest_digest"])
    return result


def _run_verified(installation, operator, request, workbook_bytes, claims_bytes, base_bytes):
    """Only an installed broker may supply an authenticated caller SID."""
    try:
        installation.verify_paths()
        if operator not in installation.operators:
            raise gg.GovernanceError("Windows caller is outside the installed operator allowlist")
        action = request["action"]
        if (set(request) != {"action", "grant", "plan"} or action not in ("dry-run", "commit")
                or not isinstance(request["grant"], str) or not request["grant"].strip()
                or (action == "dry-run" and request["plan"] is not None)
                or (action == "commit" and not ps.BATCH_ID.fullmatch(request["plan"] or ""))):
            raise gg.GovernanceError("invalid operational request or missing confirmed plan ID")
        with ps.root_lock(installation.root, 10):
            registry, binding = _load_registry(installation)
            batches = ps._committed(installation.root, installation.receipt_key,
                                    commit_format=COMMIT_FORMAT, manifest_format=MANIFEST_FORMAT)
            active = ps._selection(batches)
            if not 0 < len(workbook_bytes) <= 25_000_000 or not 0 < len(claims_bytes) <= 2_000_000 or not 0 < len(base_bytes) <= 2_000_000:
                raise gg.GovernanceError("operational input size limit exceeded")
            with TemporaryDirectory(prefix=".gg3-fixture-input-", dir=installation.root) as tmp:
                temp = Path(tmp)
                workbook, claims, base_file = (temp / name for name in ("input.xlsx", "claims.csv", "base.json"))
                workbook.write_bytes(workbook_bytes)
                claims.write_bytes(claims_bytes)
                base_file.write_bytes(base_bytes)
                base = xi.load_base_manifest(base_file)
                selected = ps._scoped_selection(registry, request["grant"], workbook, batches, active)
                authority = _authority(installation, registry, binding, operator, request["grant"], selected, base)

                def recheck():
                    if _load_registry(installation)[1] != binding:
                        raise gg.GovernanceError("signed registry changed under lock")
                    if xi.build_base_manifest(corpus.load_documents()) != base:
                        raise gg.GovernanceError("authoritative base changed under lock")

                def finalize(auth, base_digest, plan, files):
                    try:
                        recheck()
                        auth.verify(base_digest)
                        body = ps._candidate_commit(registry, binding, batches, active,
                                                    request["grant"], plan, files)
                        if body["files"] != {name: gg.digest(raw) for name, raw in files.items()}:
                            raise gg.GovernanceError("existing plan has different proposal bytes")
                        if action == "dry-run":
                            return {"status": "authorized-dry-run", "batch_id": plan, "path": None}
                        if request["plan"] != plan:
                            raise gg.GovernanceError("confirmed plan differs from current bound inputs")
                        if plan not in batches:
                            body.update(format=COMMIT_FORMAT, operator_sid=operator,
                                        decision_ref=authority.grant.decision_ref,
                                        registry_revision=installation.revision,
                                        accepted_utc=datetime.now(timezone.utc).isoformat())
                        return gg.commit_fixture(auth, base_digest, plan,
                            {**files,"commit.json":ps.seal(body, installation.receipt_key, b"commit")},
                            recheck=recheck, manifest_format=MANIFEST_FORMAT)
                    except (ValueError, TypeError, KeyError, OSError) as exc:
                        raise gg.GovernanceError(str(exc)) from exc

                report = xi.run_import(workbook, stage_dir=installation.root, base_manifest=base,
                                       claims_csv=claims, fixture_authority=authority,
                                       _fixture_commit=finalize)
                report.pop("workbook", None)
                if action == "dry-run" and (report.get("staged") or {}).get("status") == "authorized-dry-run":
                    report["dry_run"] = report["staged"]
                    report["staged"] = None
                return report
    except (ValueError, TypeError, AttributeError, KeyError, OSError, xi.IngestError) as exc:
        return {"staged": None, "governance_errors": [str(exc)]}
