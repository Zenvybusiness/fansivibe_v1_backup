"""GG3.3 offline protected registry and serialized commits for isolated fixtures.

No operational bootstrap or CLI entry point is installed.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
import hmac
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
from tempfile import gettempdir, NamedTemporaryFile
import time

from app.data.ffo import corpus
from app.data.ffo import staging_governance as gg


BATCH_ID = re.compile(r"[0-9a-f]{64}\Z")
RECORD_PATH = re.compile(r"records/[A-Za-z0-9._-]+\.json\Z")
REGISTRY_FORMAT = "gg3.3-fixture-registry/1"
COMMIT_FORMAT = "gg3.3-fixture-commit/1"


@dataclass(frozen=True)
class ProtectedFixture:
    """Out-of-band trust pins supplied only by the fixture harness."""

    registry_path: Path
    root: Path
    registry_id: str
    revision: int
    steward: str
    operator: str
    registry_key: bytes
    commit_key: bytes


def seal(body, key, purpose):
    return gg.encode({
        "body": body,
        "mac": hmac.digest(key, purpose + b"\x00" + gg.encode(body), "sha256").hex(),
    })


def _open_seal(raw, key, purpose):
    envelope = json.loads(raw)
    body = envelope["body"]
    if not hmac.compare_digest(raw, seal(body, key, purpose)):
        raise gg.GovernanceError("untrusted or noncanonical signed fixture data")
    return body


def _paths(trust):
    temp = Path(gettempdir()).resolve()
    for path in (trust.root, trust.registry_path):
        if not path.is_absolute() or path.resolve() != path or temp not in path.parents:
            raise gg.GovernanceError("protected fixture paths must resolve strictly under system temp")
    if (trust.registry_path == trust.root or trust.root in trust.registry_path.parents
            or len(trust.registry_key) < 32 or len(trust.commit_key) < 32
            or hmac.compare_digest(trust.registry_key, trust.commit_key)):
        raise gg.GovernanceError("separate fixture registry and commit trust required")


def _load_registry(trust):
    _paths(trust)
    raw = trust.registry_path.read_bytes()
    body = _open_seal(raw, trust.registry_key, b"registry")
    if (set(body) != {"format", "id", "revision", "steward", "grants", "selection", "supersession"}
            or body["format"] != REGISTRY_FORMAT or body["id"] != trust.registry_id
            or type(body["revision"]) is not int or body["revision"] != trust.revision
            or body["steward"] != trust.steward):
        raise gg.GovernanceError("registry identity, revision or steward differs from trust pins")
    return body, gg.digest(raw)


def _grant(data):
    fields = dict(data)
    scopes = tuple(gg.Scope(**scope) for scope in fields.pop("scopes"))
    allocations = []
    for entry in fields.pop("allocations"):
        values = dict(entry)
        values["scope"] = gg.Scope(**values["scope"])
        values["aliases"] = tuple(values["aliases"])
        if values["parent"] is not None:
            values["parent"] = tuple(values["parent"])
        allocations.append(gg.Allocation(**values))
    for key in ("valid_from", "valid_until"):
        fields[key] = datetime.fromisoformat(fields[key])
    fields["exclusions"] = tuple(fields["exclusions"])
    return gg.FixtureGrant(**fields, scopes=scopes, allocations=tuple(allocations))


@contextmanager
def root_lock(root, timeout):
    """Keep one persistent inode. The OS releases its lock on process exit."""
    lock_path = root / ".gg3.lock"
    if lock_path.resolve() != lock_path:
        raise gg.GovernanceError("lock path is a link")
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(lock_path, flags, 0o600)
    try:
        if os.name == "nt":
            import msvcrt

            def acquire():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        elif os.name == "posix":
            import fcntl

            def acquire():
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            raise gg.GovernanceError("no supported staging lock on this platform")
        deadline = time.monotonic() + timeout
        while True:
            try:
                acquire()
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise gg.GovernanceError("fixture staging lock timed out or refused") from exc
                time.sleep(0.02)
        yield
    finally:
        os.close(fd)


def publish_fixture_registry(trust, body, *, timeout=10):
    """Replace a signed fixture snapshot under the same lock used by consumers."""
    _paths(trust)
    data = seal(body, trust.registry_key, b"registry")
    if (body["format"] != REGISTRY_FORMAT or body["id"] != trust.registry_id
            or body["steward"] != trust.steward or body["revision"] != trust.revision):
        raise gg.GovernanceError("fixture steward or registry revision differs from trust pins")
    trust.root.mkdir(parents=True, exist_ok=True)
    with root_lock(trust.root, timeout):
        _paths(trust)
        if trust.registry_path.exists():
            previous = _open_seal(trust.registry_path.read_bytes(), trust.registry_key, b"registry")
            if (previous["id"] != trust.registry_id or previous["steward"] != trust.steward
                    or previous["revision"] >= trust.revision):
                raise gg.GovernanceError("fixture registry revision must advance")
        temporary = None
        try:
            with NamedTemporaryFile(dir=trust.registry_path.parent, prefix=".gg3-registry-", delete=False) as out:
                temporary = Path(out.name)
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            temporary.replace(trust.registry_path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def _read_batch(path, key, *, pending=False, commit_format=COMMIT_FORMAT,
                manifest_format="gg3.2-fixture-commit/1"):
    if path.resolve() != path or not path.is_dir():
        raise gg.GovernanceError("invalid committed batch directory")
    records = path / "records"
    if records.resolve() != records or not records.is_dir():
        raise gg.GovernanceError("invalid committed records directory")
    actual = {p.relative_to(path).as_posix() for p in path.iterdir()}
    actual.update(p.relative_to(path).as_posix() for p in records.iterdir())
    files = {}
    for name in actual - {"records"}:
        item = path / name
        if item.resolve() != item or not item.is_file():
            raise gg.GovernanceError("invalid committed file")
        files[name] = item.read_bytes()
    body = _open_seal(files.pop("commit.json"), key, b"commit")
    manifest = files.pop("manifest.json")
    expected = body["files"]
    batch_id = body["batch"]
    if (body["format"] != commit_format or not BATCH_ID.fullmatch(batch_id)
            or (not pending and batch_id != path.name)
            or manifest != gg.encode({"format": manifest_format, "plan_id": batch_id,
                                      "files": {**expected, "commit.json": gg.digest(seal(body, key, b"commit"))}})
            or expected != {name: gg.digest(raw) for name, raw in files.items()}
            or any(name not in ("report.json", "sidecar.json") and not RECORD_PATH.fullmatch(name)
                   for name in files)):
        raise gg.GovernanceError("committed batch inventory or content failed verification")
    report = json.loads(files["report.json"])
    if report["batch_id"] != batch_id or gg.digest(gg.encode(report["plan"])) != batch_id:
        raise gg.GovernanceError("committed batch fingerprint mismatch")
    proposals = {name: raw for name, raw in files.items() if RECORD_PATH.fullmatch(name)}
    return body, proposals


def _committed(root, key, **formats):
    """Replay immutable authenticated commits. Temporary peers are ignored."""
    batches = {}
    for path in root.iterdir():
        if path.name == ".gg3.lock" or path.name.startswith(".gg3-fixture-"):
            continue
        if not BATCH_ID.fullmatch(path.name):
            raise gg.GovernanceError("unexpected entry in protected fixture root")
        batches[path.name] = _read_batch(path, key, **formats)
    return batches


def _pin(batches, pin):
    if set(pin) != {"batch", "doc_id", "canonical_id", "version", "digest"}:
        raise gg.GovernanceError("invalid candidate pin shape")
    _, records = batches[pin["batch"]]
    raw = records[f"records/{pin['doc_id']}.json"]
    doc = json.loads(raw)
    if (gg.digest(raw) != pin["digest"] or doc["doc_id"] != pin["doc_id"]
            or doc.get("canonical_id") != pin["canonical_id"] or doc["version"] != pin["version"]
            or doc["status"] != "draft"):
        raise gg.GovernanceError("stale or mismatched candidate pin")
    return doc, raw


def pending_fixture_inventory(trust, *, timeout=10):
    """Classify interrupted temporary output without promoting or deleting it."""
    _paths(trust)
    with root_lock(trust.root, timeout):
        result = {}
        for path in trust.root.iterdir():
            if not path.name.startswith(".gg3-fixture-"):
                continue
            candidate = path / "batch"
            if path.resolve() != path or not path.is_dir():
                result[path.name] = "invalid-temporary-entry"
            elif not candidate.exists():
                result[path.name] = "no-pending-batch"
            else:
                try:
                    _read_batch(candidate, trust.commit_key, pending=True)
                except (ValueError, TypeError, KeyError, OSError):
                    result[path.name] = "incomplete-or-invalid"
                else:
                    result[path.name] = "complete-uncommitted"
        return result


def _selection(batches):
    effective = {}
    replaced = {}
    for batch, (body, records) in batches.items():
        for edge in body["predecessors"]:
            pin = edge["predecessor"]
            doc, _ = _pin(batches, pin)
            ref = (pin["batch"], doc["doc_id"])
            candidate = records.get(f"records/{doc['doc_id']}.json")
            if (pin["batch"] == batch or ref in replaced or candidate is None
                    or not edge["decision_ref"] or edge["grant_id"] != body["grant"]
                    or edge["replacement_digest"] != gg.digest(candidate)):
                raise gg.GovernanceError("conflicting or invalid committed predecessor")
            successor = json.loads(candidate)
            if any(successor.get(key) != doc.get(key) for key in (
                "version", "canonical_id", "doc_type", "entity_kind"
            )):
                raise gg.GovernanceError("committed successor changes the pinned identity or revision")
            replaced[ref] = (batch, doc["doc_id"])
    for batch, (_, records) in batches.items():
        for raw in records.values():
            doc = json.loads(raw)
            doc_id = doc["doc_id"]
            if (batch, doc_id) not in replaced:
                if doc_id in effective:
                    raise gg.GovernanceError("multiple active records for one document")
                effective[doc_id] = (batch, doc, raw)
    if len(effective) + len(replaced) != sum(len(records) for _, records in batches.values()):
        raise gg.GovernanceError("invalid successor graph")
    for ref in replaced:
        visited = set()
        while ref in replaced:
            if ref in visited:
                raise gg.GovernanceError("cyclic committed supersession")
            visited.add(ref)
            ref = replaced[ref]
    return effective


def _registry_authority(trust, registry, binding, grant_id, base_digest, selected):
    grants = {}
    owner_ids = set()
    owner_labels = set()
    for entry in registry["grants"]:
        grant = _grant(entry)
        if (grant.grant_id in grants or grant.registry_id != trust.registry_id
                or grant.registry_revision != trust.revision or grant.authority != trust.steward
                or grant.root != str(trust.root)):
            raise gg.GovernanceError("conflicting grant or grant outside pinned registry")
        grants[grant.grant_id] = grant
        if grant.revoked is False:
            for allocation in grant.allocations:
                ids = {key.casefold() for key in (allocation.canonical_id, allocation.scope.doc_id) if key}
                names = (allocation.name, allocation.proposed_label, *allocation.aliases)
                if allocation.canonical_id:
                    names += (allocation.canonical_id,)
                labels = {(allocation.scope.entity_kind, corpus._label_key(name)) for name in names}
                if ids & owner_ids or labels & owner_labels:
                    raise gg.GovernanceError("conflicting reserved IDs or labels in registry")
                owner_ids.update(ids)
                owner_labels.update(labels)
    grant = grants[grant_id]
    authority = gg.FixtureAuthority(trust.registry_id, trust.steward, trust.operator,
                                    trust.root, grant, selected, binding)
    authority.verify(base_digest)
    return authority


def _applicable_supersessions(registry, grant_id, workbook_sha):
    return [entry for entry in registry["supersession"]
            if entry["grant_id"] == grant_id and entry["workbook_sha256"] == workbook_sha]


def _scoped_selection(registry, grant_id, workbook, batches, active):
    approved = {}
    if registry["supersession"]:
        with Path(workbook).open("rb") as source:
            workbook_sha = file_digest(source, "sha256").hexdigest()
        for entry in _applicable_supersessions(registry, grant_id, workbook_sha):
            pin = entry["predecessor"]
            approved[(pin["batch"], pin["doc_id"], pin["digest"])] = entry["replacement_digest"]
    selected = []
    for pin in registry["selection"]:
        doc, raw = _pin(batches, pin)
        effective = active.get(doc["doc_id"])
        replacement = approved.get((pin["batch"], pin["doc_id"], pin["digest"]))
        if not effective or (effective[0] != pin["batch"] and replacement != gg.digest(effective[2])):
            raise gg.GovernanceError("registry selection no longer matches effective candidate")
        if replacement is None:
            selected.append(raw)
    return tuple(selected)


def _supersession(registry, grant_id, batches, active, proposals, workbook_sha):
    predecessor_edges = []
    considered = set()
    for entry in _applicable_supersessions(registry, grant_id, workbook_sha):
        pin = entry["predecessor"]
        doc, _ = _pin(batches, pin)
        doc_id = doc["doc_id"]
        replacement = proposals.get(doc_id)
        if (not entry["decision_ref"] or active.get(doc_id, (None,))[0] != pin["batch"]
                or doc_id in considered or not replacement
                or entry["replacement_digest"] != gg.digest(replacement[1])
                or any(replacement[0].get(key) != doc.get(key)
                       for key in ("version", "canonical_id", "doc_type", "entity_kind"))):
            raise gg.GovernanceError("supersession does not bind the active predecessor and exact replacement")
        considered.add(doc_id)
        predecessor_edges.append(entry)
    return considered, predecessor_edges


def _validate_overlay(active, proposals):
    overlay = {doc["doc_id"]: doc for doc in corpus.load_documents()}
    overlay.update({doc_id: doc for doc_id, (_, doc, _) in active.items()})
    overlay.update({doc_id: doc for doc_id, (doc, _) in proposals.items()})
    corpus.build_index(list(overlay.values()))


def _candidate_commit(registry, binding, batches, active, grant_id, plan, files):
    report = json.loads(files["report.json"])
    if plan in batches:
        # Reuse the receipt only after verifying the entire effective overlay.
        _validate_overlay(active, {})
        return batches[plan][0]
    proposals = {}
    for name, raw in files.items():
        if RECORD_PATH.fullmatch(name):
            doc = json.loads(raw)
            proposals[doc["doc_id"]] = (doc, raw)
    replacing, pins = _supersession(registry, grant_id, batches, active, proposals, report["workbook_sha256"])
    occupied = set(active) - replacing
    if proposals.keys() & occupied:
        raise gg.GovernanceError("document already staged without exact supersession")
    allocations = [
        allocation for entry in registry["grants"] if entry["grant_id"] == grant_id
        for allocation in entry["allocations"] if allocation["scope"]["doc_id"] in proposals
    ]
    ids = {key.casefold() for _, doc, _ in active.values()
           for key in (doc["doc_id"], doc.get("canonical_id")) if key}
    labels = {tuple(label) for body, _ in batches.values() for label in body["reservations"]}
    reservations = set()
    for entry in allocations:
        keys = {value.casefold() for value in (entry["scope"]["doc_id"], entry["canonical_id"]) if value}
        names = [entry["name"], entry["proposed_label"], *entry["aliases"]]
        if entry["canonical_id"]:
            names.append(entry["canonical_id"])
        proposed_labels = {(entry["scope"]["entity_kind"], corpus._label_key(name)) for name in names}
        if keys & ids or proposed_labels & labels:
            raise gg.GovernanceError("allocated identity or alias already staged")
        reservations.update(proposed_labels)
    _validate_overlay(active, proposals)
    return {
        "format": COMMIT_FORMAT, "batch": plan, "registry": binding,
        "grant": grant_id, "predecessors": pins, "reservations": sorted(reservations),
        "files": {name: gg.digest(raw) for name, raw in files.items()},
    }


def run_locked_fixture(trust, grant_id, workbook, base_manifest, claims_csv=None, *, timeout=10):
    """Use the existing importer under one protected lock, including commit verification."""
    from app.data.ffo import excel_import

    try:
        _paths(trust)
        if not 0 <= timeout <= 60:
            raise gg.GovernanceError("fixture lock timeout out of range")
        # Early rejection avoids creating a root for an untrusted registry.
        _load_registry(trust)
        trust.root.mkdir(parents=True, exist_ok=True)
        with root_lock(trust.root, timeout):
            registry, binding = _load_registry(trust)
            batches = _committed(trust.root, trust.commit_key)
            active = _selection(batches)
            selected = _scoped_selection(registry, grant_id, workbook, batches, active)
            authority = _registry_authority(
                trust, registry, binding, grant_id, base_manifest["manifest_digest"], selected)

            def recheck():
                if _load_registry(trust)[1] != binding:
                    raise gg.GovernanceError("registry changed under the staging lock")
                current = excel_import.build_base_manifest(corpus.load_documents())
                if current != base_manifest:
                    raise gg.GovernanceError("authoritative base changed under the staging lock")

            def commit(auth, base_digest, plan, files):
                try:
                    recheck()
                    body = _candidate_commit(registry, binding, batches, active, grant_id, plan, files)
                    if body["files"] != {name: gg.digest(raw) for name, raw in files.items()}:
                        raise gg.GovernanceError("existing plan has different proposal bytes")
                    return gg.commit_fixture(auth, base_digest, plan,
                                             {**files, "commit.json": seal(body, trust.commit_key, b"commit")},
                                             recheck=recheck)
                except (ValueError, TypeError, KeyError, OSError) as exc:
                    raise gg.GovernanceError(str(exc)) from exc

            return excel_import.run_import(workbook, stage_dir=trust.root, base_manifest=base_manifest,
                                           claims_csv=claims_csv, fixture_authority=authority,
                                           _fixture_commit=commit)
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as exc:
        return {"staged": None, "governance_errors": [str(exc)]}
