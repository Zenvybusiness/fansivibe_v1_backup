"""Offline GG3.2 fixture authority and isolated commit protocol."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import gettempdir, TemporaryDirectory

from app.data.ffo import corpus, load_schema


class GovernanceError(ValueError):
    """A fixture request cannot proceed under the supplied trust snapshot."""


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(data):
    return sha256(data).hexdigest()


EXCLUSIONS = ("review", "publish", "eligibility", "release", "schema-expansion")
FIXTURE_ID = re.compile(r"(?:test|synthetic)-[a-z0-9][a-z0-9-]*\Z")
_OPERATIONAL_SOURCE_SHAPES = frozenset({
    ("KE6", "02_Hairstyles", "term", "hair"),
    ("KE8", "04_Colors_Palettes", "term", "color"),
    ("KE6", "14_Relationships", "relationship", "hair"),
    ("KE8", "14_Relationships", "relationship", "color"),
    ("KE6", "13_Rules", "rule", "hair"),
    ("KE6", "12_Principles", "principle", "hair"),
})
CREATE_SHAPES = set(_OPERATIONAL_SOURCE_SHAPES) | {
    ("KE5", "01_Face", "term", "face"),
    ("KE5", "13_Rules", "rule", "face"),
    ("KE7", "03_Beard_Grooming", "term", "grooming"),
    ("KE9A", "05_Garments", "term", "garment"),
    ("KE9B", "06_Footwear", "term", "footwear"),
    ("KE9C", "07_Accessories", "term", "accessory"),
    ("KE10", "08_Outfits", "term", "outfit"),
    ("KE11", "09_Aesthetics", "term", "aesthetic"),
    ("KE12", "10_Occasions_Lifestyle", "term", "occasion"),
    ("KE7", "13_Rules", "rule", "grooming"),
    ("KE9A", "13_Rules", "rule", "garment"),
    ("KE9A", "13_Rules", "rule", "garment_construction"),
    ("KE9B", "13_Rules", "rule", "footwear"),
    ("KE9C", "13_Rules", "rule", "accessory"),
    ("KE10", "13_Rules", "rule", "outfit"),
    ("KE11", "13_Rules", "rule", "aesthetic"),
    ("KE12", "13_Rules", "rule", "occasion"),
    ("KE13", "13_Rules", "rule", "trend"),
    ("KE7", "14_Relationships", "relationship", "grooming"),
    ("KE9A", "14_Relationships", "relationship", "garment"),
    ("KE9B", "14_Relationships", "relationship", "footwear"),
    ("KE9C", "14_Relationships", "relationship", "accessory"),
    ("KE10", "14_Relationships", "relationship", "outfit"),
    ("KE11", "14_Relationships", "relationship", "aesthetic"),
    ("KE12", "14_Relationships", "relationship", "occasion"),
}

OPERATIONAL_RECORD_CLASS = {"term": "term", "relationship": "relationship", "rule": "rule", "principle": "principle"}


def _operational_record_class(domain, sheet, doc_type):
    if (domain, sheet, doc_type) == ("KE8", "04_Colors_Palettes", "term"):
        return "color"
    return OPERATIONAL_RECORD_CLASS[doc_type]


def _operational_shapes(operation):
    return frozenset((d, s, _operational_record_class(d, s, dt), operation, dt, ek)
                     for d, s, dt, ek in _OPERATIONAL_SOURCE_SHAPES)


OPERATIONAL_CREATE_SHAPES = _operational_shapes("create")
OPERATIONAL_UPDATE_SHAPES = _operational_shapes("update")
DEVELOPMENT_CREATE_SHAPES = frozenset(
    (d, s, _operational_record_class(d, s, dt), "create", dt, ek)
    for d, s, dt, ek in CREATE_SHAPES - _OPERATIONAL_SOURCE_SHAPES
)


def _development_create_ok(scope, allocation):
    shape = (scope.domain, scope.sheet, scope.record_class, scope.operation, scope.doc_type, scope.entity_kind)
    if shape not in DEVELOPMENT_CREATE_SHAPES or allocation.status != "reserved":
        return False
    if scope.doc_type == "term":
        if allocation.canonical_id is None or not scope.doc_id.startswith("term-"):
            return False
        return not FIXTURE_ID.fullmatch(scope.doc_id) and not FIXTURE_ID.fullmatch(allocation.canonical_id)
    if scope.doc_type in ("rule", "principle"):
        return (scope.doc_id.startswith("rule-") and allocation.canonical_id is None
                and not FIXTURE_ID.fullmatch(scope.doc_id))
    if scope.doc_type == "relationship":
        return (allocation.canonical_id is None and bool(scope.doc_id)
                and not FIXTURE_ID.fullmatch(scope.doc_id))
    return False


def _operational_create_ok(scope, allocation):
    shape = (scope.domain, scope.sheet, scope.record_class, scope.operation, scope.doc_type, scope.entity_kind)
    if shape not in OPERATIONAL_CREATE_SHAPES or allocation.status != "reserved":
        return False
    if scope.doc_type == "term":
        if allocation.canonical_id is None or not scope.doc_id.startswith("term-"):
            return False
        if scope.sheet == "02_Hairstyles":
            return (scope.doc_id.startswith("term-hair-") and allocation.canonical_id.startswith("hair-")
                    and bool(allocation.family) and bool(allocation.hair_profile_json))
        return True
    if scope.doc_type in ("rule", "principle"):
        return scope.doc_id.startswith("rule-") and allocation.canonical_id is None
    if scope.doc_type == "relationship":
        return allocation.canonical_id is None and bool(scope.doc_id)
    return False


def _operational_update_ok(scope):
    shape = (scope.domain, scope.sheet, scope.record_class, scope.operation, scope.doc_type, scope.entity_kind)
    if shape not in OPERATIONAL_UPDATE_SHAPES:
        return False
    if scope.doc_type == "term":
        return scope.doc_id.startswith("term-hair-") if scope.sheet == "02_Hairstyles" else scope.doc_id.startswith("term-")
    if scope.doc_type in ("rule", "principle"):
        return scope.doc_id.startswith("rule-")
    if scope.doc_type == "relationship":
        return bool(scope.doc_id)
    return False


@dataclass(frozen=True)
class Scope:
    domain: str
    sheet: str
    record_class: str
    operation: str
    doc_type: str
    entity_kind: str
    doc_id: str


@dataclass(frozen=True)
class Allocation:
    scope: Scope
    proposed_label: str
    canonical_id: str | None
    name: str
    aliases: tuple[str, ...] = ()
    status: str = "reserved"
    parent: tuple[str, int] | None = None
    family: str | None = None
    hair_profile_json: str | None = None


@dataclass(frozen=True)
class FixtureGrant:
    registry_id: str
    registry_revision: int
    grant_id: str
    grant_revision: int
    decision_ref: str
    authority: str
    operator: str
    base_digest: str
    root: str
    valid_from: datetime
    valid_until: datetime
    revocation_ref: str
    scopes: tuple[Scope, ...]
    allocations: tuple[Allocation, ...]
    revoked: bool = False
    exclusions: tuple[str, ...] = EXCLUSIONS
    format: str = "gg3.2-fixture-registry/1"


@dataclass(frozen=True)
class FixtureAuthority:
    """Python test injection only. The importer has no operational bootstrap."""

    registry_id: str
    authority: str
    authenticated_operator: str
    output_root: Path
    grant: FixtureGrant
    selected_drafts: tuple[bytes, ...] = ()
    registry_binding: str | None = None

    def verify(self, base_digest):
        grant = self.grant
        root = self.output_root
        if (not root.is_absolute() or Path(gettempdir()).resolve() not in root.resolve().parents
                or root != root.resolve() or str(root) != grant.root):
            raise GovernanceError("fixture output must use the exact trusted temporary root")
        return self._verify_grant(base_digest, "gg3.2-fixture-registry/1")

    def _verify_grant(self, base_digest, expected_format):
        grant = self.grant
        now = datetime.now(timezone.utc)
        if (grant.format != expected_format
                or type(grant.registry_revision) is not int or grant.registry_revision < 1
                or type(grant.grant_revision) is not int or grant.grant_revision < 1
                or not all(isinstance(value, str) and value.strip() for value in (
                    grant.registry_id, grant.grant_id, grant.authority, grant.operator,
                    grant.decision_ref, grant.revocation_ref))
                or grant.registry_id != self.registry_id or grant.authority != self.authority
                or grant.operator != self.authenticated_operator or grant.revoked is not False
                or grant.base_digest != base_digest or grant.exclusions != EXCLUSIONS
                or not isinstance(grant.valid_from, datetime) or grant.valid_from.utcoffset() is None
                or not isinstance(grant.valid_until, datetime) or grant.valid_until.utcoffset() is None
                or not grant.valid_from <= now < grant.valid_until):
            raise GovernanceError("invalid, inactive or unbound fixture grant")
        scopes = grant.scopes
        if (not isinstance(scopes, tuple) or not isinstance(grant.allocations, tuple) or not scopes
                or any(type(s) is not Scope or any(
                    not isinstance(v, str) or not v.strip() or "*" in v for v in asdict(s).values()
                ) or s.operation not in ("create", "update") for s in scopes)
                or len(set(scopes)) != len(scopes)):
            raise GovernanceError("invalid or conflicting grant scopes")
        if any(type(a) is not Allocation for a in grant.allocations):
            raise GovernanceError("invalid allocation record")
        if {a.scope for a in grant.allocations} != {s for s in scopes if s.operation == "create"}:
            raise GovernanceError("create scopes require exact allocations")
        return grant

    def fingerprint(self):
        value = asdict(self.grant)
        for key in ("valid_from", "valid_until"):
            value[key] = value[key].isoformat()
        if self.registry_binding is not None:
            value["registry_binding"] = self.registry_binding
        value["selected_drafts"] = [digest(raw) for raw in self.selected_drafts]
        return digest(encode(value))


@dataclass(frozen=True)
class OperationalUpdateAuthority(FixtureAuthority):
    """Internal authority supplied only after the installed broker verifies trust."""

    def verify(self, base_digest):
        root = self.output_root
        if not root.is_absolute() or root.resolve() != root or str(root) != self.grant.root:
            raise GovernanceError("operational output differs from the protected root")
        grant = self._verify_grant(base_digest, "gg3-o2-update-grant/1")
        if not self.registry_binding:
            raise GovernanceError("operational authority requires a registry binding")
        if grant.allocations:
            allocated = {a.scope for a in grant.allocations}
            by_scope = {a.scope: a for a in grant.allocations}
            if (len(allocated) != len(grant.allocations) or allocated != set(grant.scopes)
                    or not all(_operational_create_ok(s, by_scope[s]) for s in grant.scopes)):
                raise GovernanceError("operational create authority requires exact supported allocations")
            return grant
        if any(not _operational_update_ok(s) for s in grant.scopes):
            raise GovernanceError("operational authority is limited to exact supported record updates")
        return grant


@dataclass(frozen=True)
class DevelopmentKnowledgeAuthority(FixtureAuthority):
    """Development-only authority for real identities under approved create shapes."""

    def verify(self, base_digest):
        root = self.output_root
        if (not root.is_absolute() or Path(gettempdir()).resolve() not in root.resolve().parents
                or root != root.resolve() or str(root) != self.grant.root):
            raise GovernanceError("development output must use the exact trusted temporary root")
        grant = self._verify_grant(base_digest, "gg3-dev-knowledge-grant/1")
        if not self.registry_binding:
            raise GovernanceError("development authority requires a registry binding")
        if not grant.allocations:
            raise GovernanceError("development create authority requires exact supported allocations")
        allocated = {a.scope for a in grant.allocations}
        by_scope = {a.scope: a for a in grant.allocations}
        if (len(allocated) != len(grant.allocations) or allocated != set(grant.scopes)
                or any(s.operation != "create" or not _development_create_ok(s, by_scope[s])
                       for s in grant.scopes)):
            raise GovernanceError("development create authority requires exact supported allocations")
        return grant


def prepare(authorization, docs, base_digest):
    """Reconcile only the explicit trusted fixture selection and allocations."""
    grant = authorization.verify(base_digest)
    operational = type(authorization) is OperationalUpdateAuthority
    development = type(authorization) is DevelopmentKnowledgeAuthority
    by_id = {doc["doc_id"]: doc for doc in docs}
    selected = {}
    for raw in authorization.selected_drafts:
        doc = json.loads(raw)
        doc_id = doc["doc_id"]
        if doc["status"] != "draft" or doc_id in selected:
            raise GovernanceError("selected candidates must be unique drafts")
        base = by_id.get(doc_id)
        if base and any(base.get(key) != doc.get(key) for key in (
            "canonical_id", "version", "doc_type", "entity_kind"
        )):
            raise GovernanceError("selected draft does not preserve its exact base identity")
        if not base:
            operational_pin = (operational and isinstance(doc_id, str) and doc_id.startswith("term-hair-")
                               and (not doc.get("canonical_id") or str(doc["canonical_id"]).startswith("hair-")))
            development_pin = (development and isinstance(doc_id, str) and not FIXTURE_ID.fullmatch(doc_id)
                               and (not doc.get("canonical_id")
                                    or not FIXTURE_ID.fullmatch(str(doc["canonical_id"]))))
            if development and not development_pin:
                raise GovernanceError("development candidates must use real identities")
            if not development and not operational_pin and (not FIXTURE_ID.fullmatch(doc_id) or (
                doc.get("canonical_id") and not FIXTURE_ID.fullmatch(doc["canonical_id"])
            )):
                raise GovernanceError("new selected candidates must have fixture identities")
        selected[doc_id] = doc
    effective = {**by_id, **selected}
    authoritative = corpus.build_index(docs)
    index = corpus.build_index(list(effective.values()))
    occupied = {key.casefold() for doc in (*docs, *selected.values())
                for key in (doc["doc_id"], doc.get("canonical_id")) if key}
    reservations = set()
    labels = set()
    allocations = {}
    for allocation in grant.allocations:
        scope = allocation.scope
        shape = (scope.domain, scope.sheet, scope.doc_type, scope.entity_kind)
        ids = {scope.doc_id}
        if allocation.canonical_id is not None:
            ids.add(allocation.canonical_id)
        if operational or development:
            if scope.doc_type == "term":
                if operational and scope.sheet == "02_Hairstyles":
                    identity_ok = (scope.doc_id.startswith("term-hair-")
                                   and allocation.canonical_id is not None
                                   and allocation.canonical_id.startswith("hair-")
                                   and not any(FIXTURE_ID.fullmatch(key) for key in ids))
                else:
                    identity_ok = (scope.doc_id.startswith("term-")
                                   and allocation.canonical_id is not None
                                   and not any(FIXTURE_ID.fullmatch(key) for key in ids))
            else:
                prefix_ok = scope.doc_id.startswith("rule-") if scope.doc_type in ("rule", "principle") else bool(scope.doc_id)
                identity_ok = prefix_ok and not any(FIXTURE_ID.fullmatch(key) for key in ids)
        else:
            identity_ok = all(isinstance(key, str) and FIXTURE_ID.fullmatch(key) for key in ids)
        if (shape not in CREATE_SHAPES or allocation.status != "reserved"
                or (scope.doc_type == "term") != (allocation.canonical_id is not None)
                or not identity_ok
                or not isinstance(allocation.aliases, tuple)
                or (scope.entity_kind != "hair" or scope.doc_type != "term")
                and (allocation.family is not None or allocation.parent is not None or allocation.hair_profile_json is not None)):
            raise GovernanceError("invalid fixture allocation")
        selected_allocation = selected.get(scope.doc_id)
        if (authorization.registry_binding and selected_allocation
                and scope.doc_id not in by_id
                and selected_allocation.get("canonical_id") == allocation.canonical_id
                and selected_allocation["doc_type"] == scope.doc_type
                and selected_allocation["entity_kind"] == scope.entity_kind
                and (scope.doc_type == "relationship" or selected_allocation["payload"].get("name") == allocation.name)):
            # Consumed allocations remain reserved in the locked registry.
            # They can be selected for internal linking, never created again.
            continue
        if ids & (occupied | reservations):
            raise GovernanceError("allocated ID collides with an existing or reserved identity")
        reservations.update(ids)
        names = (allocation.proposed_label, allocation.name, *allocation.aliases)
        if allocation.canonical_id:
            names += (allocation.canonical_id,)
        if any(not isinstance(name, str) or not corpus._label_key(name) for name in names):
            raise GovernanceError("empty allocation label")
        keys = {(scope.entity_kind, corpus._label_key(name)) for name in names}
        if keys & labels:
            raise GovernanceError("allocated name or alias collides with a reservation")
        labels.update(keys)
        for name in names:
            for lookup in (authoritative, index):
                resolution = corpus.resolve_concept(lookup, name, entity_kind=scope.entity_kind)
                if resolution.kind != "unknown":
                    kind = resolution.kind
                    if kind not in ("ambiguous", "exact") and any(
                        corpus._label_key(alias) == corpus._label_key(name)
                        and target in resolution.canonical_ids
                        for alias, target in lookup["aliases"].items()
                    ):
                        kind = "existing alias"
                    raise GovernanceError(f"allocated label resolves as {kind}: {name}")
        if scope.sheet == "02_Hairstyles":
            verify_hair_family(allocation, index)
        key = (scope.domain, scope.sheet, allocation.proposed_label)
        if key in allocations:
            raise GovernanceError("multiple allocations for the same proposed label")
        allocations[key] = allocation
    return allocations, effective, selected


def verify_hair_family(allocation, index):
    family = allocation.family
    families = load_schema("hair")["properties"]["profile"]["properties"]["family"]["enum"]
    profile = json.loads(allocation.hair_profile_json or "null")
    if family not in families or not isinstance(profile, dict) or profile.get("family") != family:
        raise GovernanceError("hairstyle allocation requires an existing controlled family")
    if allocation.parent is None:
        return
    canonical_id, revision = allocation.parent
    parent = index["by_canonical"].get(("term", canonical_id))
    if (not parent or parent["entity_kind"] != "hair" or type(revision) is not int
            or parent["version"] != revision or parent["payload"].get("variant_of")
            or parent["payload"].get("profile", {}).get("family") != family):
        raise GovernanceError("variant parent revision or family does not match")


def commit_fixture(authorization, base_digest, plan_id, files, *, recheck=None,
                   manifest_format="gg3.2-fixture-commit/1"):
    root = authorization.output_root
    final = root / plan_id
    manifest = {"format": manifest_format, "plan_id": plan_id,
                "files": {name: digest(data) for name, data in files.items()}}
    files = {**files, "manifest.json": encode(manifest)}

    def verify_authority():
        authorization.verify(base_digest)
        if recheck is not None:
            recheck()

    def verify_existing():
        verify_authority()
        if final.is_symlink() or final.resolve() != final or not final.is_dir():
            raise GovernanceError("invalid existing fixture batch path")
        records = final / "records"
        if records.is_symlink() or records.resolve() != records or not records.is_dir():
            raise GovernanceError("invalid existing fixture record directory")
        expected = set(files) | {"records"}
        actual = {p.relative_to(final).as_posix() for p in final.iterdir()}
        actual.update(p.relative_to(final).as_posix() for p in records.iterdir())
        if actual != expected:
            raise GovernanceError("existing fixture batch inventory differs")
        for name, expected_bytes in files.items():
            path = final / name
            if path.is_symlink() or path.resolve() != path or not path.is_file() or path.read_bytes() != expected_bytes:
                raise GovernanceError(f"existing fixture batch failed integrity: {name}")
        return {"batch_id": plan_id, "path": str(final), "status": "existing"}

    verify_authority()
    if final.exists() or final.is_symlink():
        return verify_existing()
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".gg3-fixture-", dir=root) as temporary:
        pending = Path(temporary) / "batch"
        (pending / "records").mkdir(parents=True)
        for name, data in files.items():
            item = pending / name
            item.write_bytes(data)
            if recheck is not None:
                with item.open("r+b") as staged_file:
                    os.fsync(staged_file.fileno())
        verify_authority()
        try:
            pending.rename(final)
        except OSError:
            if final.exists() or final.is_symlink():
                return verify_existing()
            raise
    return {"batch_id": plan_id, "path": str(final), "status": "staged"}
