"""GG3.3 protected fixture integration and cross-process acceptance."""

from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
import json
import multiprocessing
import os
from pathlib import Path

import pytest

from app.data.ffo import corpus, excel_import, protected_staging as ps, staging_governance as gg
from tests.test_ffo_excel_import import (
    _claims_file, _manifest, build_workbook, contract, corpus_docs, full_sheets, governed_case,
)


def _grant_entry(grant):
    value = asdict(grant)
    for key in ("valid_from", "valid_until"):
        value[key] = value[key].isoformat()
    return value


def _write_registry(trust, body):
    trust.registry_path.write_bytes(ps.seal(body, trust.registry_key, b"registry"))


@pytest.fixture
def protected_case(governed_case, tmp_path, contract):
    _, access, sheets, claims = governed_case
    trust = ps.ProtectedFixture(tmp_path / "registry.json", tmp_path / "protected", "registry", 1,
                                "steward", "operator", b"fixture-registry-key:" * 2,
                                b"fixture-writer-key:" * 2)
    grant = replace(access.grant, registry_id=trust.registry_id, authority=trust.steward,
                    operator=trust.operator, root=str(trust.root))
    body = {"format": ps.REGISTRY_FORMAT, "id": trust.registry_id, "revision": trust.revision,
            "steward": trust.steward, "grants": [_grant_entry(grant)],
            "selection": [], "supersession": []}
    _write_registry(trust, body)

    def inputs(name, include=("hair", "color", "relationship", "update"), *, change=None):
        defaults = full_sheets(contract, {})
        for kind, sheet, index in (("hair", "02_Hairstyles", 0), ("color", "04_Colors_Palettes", 0),
                                   ("relationship", "14_Relationships", 0),
                                   ("update", "04_Colors_Palettes", 1)):
            if kind not in include:
                continue
            row = dict(sheets[sheet][index])
            if change:
                change(kind, row)
            if not defaults[sheet][0]["collection_record_id"]:
                defaults[sheet].clear()
            defaults[sheet].append(row)
        defaults["15_Evidence"] = sheets["15_Evidence"]
        folder = tmp_path / name
        folder.mkdir()
        workbook = build_workbook(folder / "input.xlsx", defaults)
        selected = [row for row in claims if (
            row[1] == "test-gg3-hair-doc" and "hair" in include
            or row[1] == "test-gg3-color-doc" and "color" in include
            or row[1] == "test-gg3-relation" and "relationship" in include
        )]
        return workbook, _claims_file(folder, selected)

    return trust, grant, body, inputs


def _run(trust, grant, pair, *, timeout=10, manifest=None):
    workbook, claims = pair
    return ps.run_locked_fixture(trust, grant.grant_id, workbook, manifest or _manifest(), claims,
                                 timeout=timeout)


def _status(result):
    return (result.get("staged") or {}).get("status")


def _writer(trust, grant, pair, binding, barrier, results):
    barrier.wait(30)
    workbook, claims = pair
    result = ps.run_locked_fixture(trust, grant.grant_id, workbook, binding, claims, timeout=30)
    results.put((_status(result), result))


def _concurrent(trust, grant, *pairs):
    ctx = multiprocessing.get_context("spawn")
    barrier = ctx.Barrier(len(pairs) + 1)
    results = ctx.Queue()
    workers = [ctx.Process(target=_writer, args=(trust, grant, pair, _manifest(), barrier, results))
               for pair in pairs]
    try:
        for worker in workers:
            worker.start()
        barrier.wait(30)
        output = [results.get(timeout=75) for _ in pairs]
        for worker in workers:
            worker.join(15)
            assert worker.exitcode == 0
        return output
    finally:
        for worker in workers:
            if worker.is_alive():
                worker.terminate()
                worker.join(10)
        results.close()
        results.join_thread()


def _pin(trust, batch, doc_id):
    raw = (trust.root / batch / "records" / f"{doc_id}.json").read_bytes()
    doc = json.loads(raw)
    return {"batch": batch, "doc_id": doc_id, "canonical_id": doc.get("canonical_id"),
            "version": doc["version"], "digest": gg.digest(raw)}


def _active(trust):
    return ps._selection(ps._committed(trust.root, trust.commit_key))


def test_gg33_mixed_registry_and_customer_lifecycle(protected_case):
    trust, grant, _, inputs = protected_case
    pair = inputs("mixed")
    result = _run(trust, grant, pair)
    assert _status(result) == "staged", result
    replay = _run(trust, grant, pair)
    assert _status(replay) == "existing", replay
    assert replay["batch_id"] == result["batch_id"]
    active = _active(trust)
    assert set(active) == {"test-gg3-hair-doc", "test-gg3-color-doc", "test-gg3-relation", "term-beige"}
    base = {d["doc_id"]: d for d in corpus.load_documents()}
    a = corpus.build_index(list(base.values()))
    b = corpus.build_index(list((base | {key: item[1] for key, item in active.items()}).values()))
    hair = b["by_id"]["test-gg3-hair-doc"]
    assert hair["payload"]["variant_of"] == {"canonical_id": "hair-buzz", "revision": 1}
    assert hair["payload"]["profile"]["family"] == "short"
    assert hair["claims"][0]["evidence"][0]["locator"] == "Fixture observations"
    assert b["by_id"]["test-gg3-relation"]["subject"] == hair["canonical_id"]
    assert b["by_id"]["term-beige"]["version"] == a["by_id"]["term-beige"]["version"]
    assert all(item[1]["status"] == "draft" and not corpus.is_customer_evidence(item[1], b)
               for item in active.values())
    authoritative = corpus.load_documents()
    assert corpus.content_digest(authoritative) == _manifest()["corpus_full_digest"]
    assert corpus.customer_canonical_index(corpus.build_index(authoritative)) == corpus.customer_canonical_index(a)


@pytest.mark.parametrize("case", ["untrusted", "bad-revision", "wrong-operator", "revoked",
                                  "expired", "grant-missing", "reserved-id", "reserved-alias",
                                  "bad-base"])
def test_gg33_registry_fails_closed(protected_case, case):
    trust, grant, body, inputs = protected_case
    pair = inputs(case, ("color",))
    manifest = _manifest()
    if case == "untrusted":
        trust.registry_path.write_bytes(ps.seal(body, b"untrusted" * 4, b"registry"))
    elif case == "bad-revision":
        trust = replace(trust, revision=2)
    elif case == "wrong-operator":
        trust = replace(trust, operator="other")
    elif case == "revoked":
        body["grants"][0]["revoked"] = True
        _write_registry(trust, body)
    elif case == "expired":
        body["grants"][0]["valid_until"] = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        _write_registry(trust, body)
    elif case == "grant-missing":
        grant = replace(grant, grant_id="unallocated")
    elif case in ("reserved-id", "reserved-alias"):
        extra = _grant_entry(replace(grant, grant_id="other"))
        entry = extra["allocations"][1]
        if case == "reserved-alias":
            entry["canonical_id"] = "test-other-id"
            entry["scope"]["doc_id"] = "test-other-doc"
        extra["allocations"] = [entry]
        extra["scopes"] = [entry["scope"]]
        body["grants"].append(extra)
        _write_registry(trust, body)
    elif case == "bad-base":
        manifest = dict(manifest, manifest_digest="stale")
    result = _run(trust, grant, pair, manifest=manifest)
    assert _status(result) is None and result["governance_errors"], result
    assert not trust.root.exists() or not _active(trust)


@pytest.mark.parametrize("race", ["identity", "normalized-alias", "update", "retry", "compatible"])
def test_gg33_cross_process_writers(protected_case, race):
    trust, grant, body, inputs = protected_case
    if race == "normalized-alias":
        color = grant.allocations[1]
        scope = replace(color.scope, doc_id="test-gg3-competing-doc")
        rival = replace(color, scope=scope, canonical_id="test-gg3-competing-id", name="Other shade",
                        proposed_label="Other request", aliases=("workshop_fixture-shade",))
        rival_grant = replace(grant, grant_id="competing", scopes=(scope,), allocations=(rival,))
        body["grants"].append(_grant_entry(rival_grant))
        _write_registry(trust, body)
    include = ("update",) if race == "update" else ("color",)
    before = inputs("first", include)

    def modify(kind, row):
        if kind == "update":
            row["color_family"] = "warm"
        elif kind == "color":
            row["collection_record_id"] = "SECOND-COLOR"

    after = before if race == "retry" else inputs(
        "second", ("hair", "relationship") if race == "compatible" else include, change=modify)
    results = _concurrent(trust, grant, before, after)
    statuses = [value[0] for value in results]
    if race == "normalized-alias":
        assert statuses == [None, None], results
        assert all("conflicting reserved" in result["governance_errors"][0] for _, result in results)
        assert not _active(trust)
    elif race == "retry":
        assert set(statuses) == {"staged", "existing"}, results
        assert results[0][1]["batch_id"] == results[1][1]["batch_id"]
    elif race == "compatible":
        assert statuses == ["staged", "staged"], results
        assert len(_active(trust)) == 3
    else:
        assert set(statuses) == {"staged", "not-staged-fixture-integrity-failure"}, results
        assert len(_active(trust)) == 1
    assert all(not p.name.startswith(".gg3-fixture-") for p in trust.root.iterdir())


def test_gg33_supersession_and_stale_selection(protected_case):
    trust, grant, body, inputs = protected_case
    first = _run(trust, grant, inputs("first", ("update",)))
    assert _status(first) == "staged", first
    pin = _pin(trust, first["batch_id"], "term-beige")
    predecessor_path = trust.root / pin["batch"] / "records" / "term-beige.json"
    predecessor = predecessor_path.read_bytes()

    def modify(kind, row):
        row["color_family"] = "warm"

    second = inputs("second", ("update",), change=modify)
    replacement = json.loads(predecessor)
    replacement["payload"]["semantic_family"] = "warm"
    successor = {"predecessor": dict(pin, digest="stale"), "grant_id": grant.grant_id,
                 "decision_ref": "DEC-041/supersession-fixture",
                 "workbook_sha256": gg.digest(second[0].read_bytes()),
                 "replacement_digest": gg.digest(gg.encode(replacement))}
    body["supersession"] = [successor]
    _write_registry(trust, body)
    stale = _run(trust, grant, second)
    assert _status(stale) == "not-staged-fixture-integrity-failure", stale
    successor["predecessor"] = pin
    body["selection"] = [pin]
    _write_registry(trust, body)
    advanced = _run(trust, grant, second)
    assert _status(advanced) == "staged", advanced
    assert _active(trust)["term-beige"][0] == advanced["batch_id"]
    assert predecessor_path.read_bytes() == predecessor
    assert _status(_run(trust, grant, second)) == "existing"
    body["selection"] = [pin]
    _write_registry(trust, body)
    result = _run(trust, grant, inputs("third", ("color",)))
    assert _status(result) is None and "effective candidate" in result["governance_errors"][0]


def _crashing_writer(trust, grant, pair, binding, point):
    write = Path.write_bytes
    rename = Path.rename
    read_batch = ps._read_batch

    def write_or_crash(path, data):
        if ((point == "record" and path.parent.name == "records")
                or (point == "manifest" and path.name == "manifest.json")):
            os._exit(19)
        return write(path, data)

    def rename_or_crash(path, target):
        if point == "before-rename":
            os._exit(19)
        result = rename(path, target)
        if point == "after-rename":
            os._exit(19)
        return result

    def read_or_crash(path, key):
        if point == "recovery":
            os._exit(19)
        return read_batch(path, key)

    Path.write_bytes = write_or_crash
    Path.rename = rename_or_crash
    ps._read_batch = read_or_crash
    if point == "before-write":
        trust.root.mkdir(exist_ok=True)
        with ps.root_lock(trust.root, 10):
            os._exit(19)
    workbook, claims = pair
    ps.run_locked_fixture(trust, grant.grant_id, workbook, binding, claims)


@pytest.mark.parametrize("point", ["before-write", "record", "manifest", "before-rename",
                                   "after-rename", "recovery"])
def test_gg33_process_interruption_and_recovery(protected_case, point):
    trust, grant, _, inputs = protected_case
    pair = inputs("crash", ("color",))
    if point == "recovery":
        assert _status(_run(trust, grant, pair)) == "staged"
    ctx = multiprocessing.get_context("spawn")
    worker = ctx.Process(target=_crashing_writer, args=(trust, grant, pair, _manifest(), point))
    worker.start()
    try:
        worker.join(45)
        assert worker.exitcode == 19
    finally:
        if worker.is_alive():
            worker.terminate()
            worker.join(10)
    pending = set(ps.pending_fixture_inventory(trust).values())
    if point in ("record", "manifest"):
        assert pending == {"incomplete-or-invalid"}
    elif point == "before-rename":
        assert pending == {"complete-uncommitted"}
    elif point == "after-rename":
        assert pending == {"no-pending-batch"}
    else:
        assert not pending
    observed = _active(trust)
    assert bool(observed) == (point in ("after-rename", "recovery"))
    result = _run(trust, grant, pair)
    assert _status(result) == ("existing" if observed else "staged"), result
    assert len(_active(trust)) == 1


def test_gg33_tampering_and_changed_input(protected_case):
    trust, grant, _, inputs = protected_case
    pair = inputs("first", ("color",))
    first = _run(trust, grant, pair)
    assert _status(first) == "staged", first
    pair[1].write_bytes(pair[1].read_bytes().replace(b"Controlled fixture condition", b"Another condition"))
    changed = _run(trust, grant, pair)
    assert changed["batch_id"] != first["batch_id"]
    assert _status(changed) == "not-staged-fixture-integrity-failure"
    folder = trust.root / first["batch_id"]
    manifest = folder / "manifest.json"
    raw = manifest.read_bytes()
    manifest.write_bytes(b"{}")
    corrupt = _run(trust, grant, inputs("second", ("update",)))
    assert _status(corrupt) is None and corrupt["governance_errors"]
    assert manifest.read_bytes() == b"{}"
    manifest.write_bytes(raw)
    (folder / "records" / "test-gg3-color-doc.json").write_bytes(b"{}")
    corrupt = _run(trust, grant, pair)
    assert _status(corrupt) is None and corrupt["governance_errors"]

def _observed_waiter(trust, grant, pair, binding, read_event, result_queue):
    load_registry = ps._load_registry

    def observe(value):
        result = load_registry(value)
        read_event.set()
        return result

    ps._load_registry = observe
    workbook, claims = pair
    result_queue.put(ps.run_locked_fixture(trust, grant.grant_id, workbook, binding, claims, timeout=15))


@pytest.mark.parametrize("change", ["revocation", "reservation"])
def test_gg33_reloads_registry_after_lock(protected_case, change):
    trust, grant, body, inputs = protected_case
    trust.root.mkdir()
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue()
    event = ctx.Event()
    pair = inputs("waiting", ("color",))
    worker = ctx.Process(target=_observed_waiter, args=(trust, grant, pair, _manifest(), event, queue))
    try:
        with ps.root_lock(trust.root, 5):
            worker.start()
            assert event.wait(20)
            if change == "revocation":
                body["grants"][0]["revoked"] = True
            else:
                extra = _grant_entry(replace(grant, grant_id="later-claimant"))
                body["grants"].append(extra)
            _write_registry(trust, body)
        result = queue.get(timeout=30)
        assert _status(result) is None and result["governance_errors"], result
        assert not _active(trust)
        worker.join(15)
        assert worker.exitcode == 0
    finally:
        if worker.is_alive():
            worker.terminate()
            worker.join(10)
        queue.close()
        queue.join_thread()


def test_gg33_registry_revocation_during_write(protected_case, monkeypatch):
    trust, grant, body, inputs = protected_case
    pair = inputs("revoking", ("color",))
    write = Path.write_bytes

    def revoke(path, data):
        count = write(path, data)
        if path.name == "manifest.json":
            body["grants"][0]["revoked"] = True
            _write_registry(trust, body)
        return count

    monkeypatch.setattr(Path, "write_bytes", revoke)
    result = _run(trust, grant, pair)
    assert _status(result) == "not-staged-fixture-integrity-failure", result
    assert "registry changed" in result["governance_errors"][0]
    assert not _active(trust)


def test_gg33_reissued_unstaged_reservation_and_staged_alias_conflict(protected_case):
    trust, grant, body, inputs = protected_case
    body["grants"][0]["revoked"] = True
    replacement = replace(grant, grant_id="exact-reissue")
    body["grants"].append(_grant_entry(replacement))
    _write_registry(trust, body)
    first = _run(trust, replacement, inputs("reissued", ("color",)))
    assert _status(first) == "staged", first

    body["grants"][1]["revoked"] = True
    original = grant.allocations[1]
    scope = replace(original.scope, doc_id="test-other-color-doc")
    rival = replace(original, scope=scope, proposed_label="Rival request", canonical_id="test-other-color",
                    name="Rival shade", aliases=("workshop_fixture-shade",))
    rival_grant = replace(grant, grant_id="rival", scopes=(scope,), allocations=(rival,))
    body["grants"].append(_grant_entry(rival_grant))
    _write_registry(trust, body)

    def modify(kind, row):
        row.update(proposed_new_identity=rival.proposed_label, display_name=rival.name,
                   aliases=rival.aliases[0])

    pair = inputs("alias-rival", ("color",), change=modify)
    pair[1].write_bytes(pair[1].read_bytes().replace(b"test-gg3-color-doc", b"test-other-color-doc"))
    stopped = _run(trust, rival_grant, pair)
    assert _status(stopped) == "not-staged-fixture-integrity-failure", stopped
    assert "alias already staged" in stopped["governance_errors"][0]
    assert len(_active(trust)) == 1


def test_gg33_historical_ke5_inventory():
    import csv

    register = (excel_import.ROOT / "docs/validation/knowledge_expansion/ke5/KE5_FINAL_STAGING_REGISTER.csv")
    with register.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    selected = {}
    for row in rows:
        data = (excel_import.ROOT / row["staged_path"]).read_bytes()
        # Register hashes were generated on CRLF bytes; accept exact bytes or LF->CRLF equivalence only.
        assert gg.digest(data) == row["record_sha256"] or (
            b"\r\n" not in data and gg.digest(data.replace(b"\n", b"\r\n")) == row["record_sha256"]
        )
        if row["batch_id"] != "ca001a24e54c78b3":
            doc = json.loads(data)
            assert doc["status"] == "draft" and doc["doc_id"] not in selected
            selected[doc["doc_id"]] = doc
    base = corpus.load_documents()
    overlay = list(({d["doc_id"]: d for d in base} | selected).values())
    candidate = corpus.build_index(overlay)
    authority = corpus.build_index(base)
    assert (len(rows), len(selected), len(overlay), sum(len(d.get("claims", ())) for d in overlay)) == (
        16, 15, 489, 448)
    assert not any(corpus.is_customer_evidence(doc, candidate) for doc in selected.values())
    assert corpus.customer_canonical_index(candidate) == corpus.customer_canonical_index(authority)
    assert corpus.content_digest([d for d in overlay if corpus.is_published(d)]) == corpus.content_digest(
        [d for d in base if corpus.is_published(d)])

def test_gg33_links_to_explicitly_selected_prior_candidate(protected_case):
    trust, grant, body, inputs = protected_case
    first = _run(trust, grant, inputs("first", ("hair",)))
    assert _status(first) == "staged", first
    body["selection"] = [_pin(trust, first["batch_id"], "test-gg3-hair-doc")]
    _write_registry(trust, body)
    relation = _run(trust, grant, inputs("link", ("relationship",)))
    assert _status(relation) == "staged", relation
    assert _active(trust)["test-gg3-relation"][1]["subject"] == "test-gg3-hair"
    repeated_create = _run(trust, grant, inputs("duplicate", ("hair",)))
    assert _status(repeated_create) == "not-staged-blocking-outcomes-present"

def test_gg33_steward_publishes_new_revision_and_old_pin_fails(protected_case):
    trust, grant, body, inputs = protected_case
    pair = inputs("revoked", ("color",))
    revised = replace(trust, revision=2)
    body["revision"] = 2
    body["grants"] = [_grant_entry(replace(grant, registry_revision=2, revoked=True))]
    ps.publish_fixture_registry(revised, body)
    old = _run(trust, grant, pair)
    assert _status(old) is None and "revision" in old["governance_errors"][0]
    current = _run(revised, grant, pair)
    assert _status(current) is None and "inactive" in current["governance_errors"][0]
    with pytest.raises(gg.GovernanceError, match="must advance"):
        ps.publish_fixture_registry(revised, body)

@pytest.mark.parametrize("change", ["mapping", "schema", "claims-absence", "registry"])
def test_gg33_fingerprint_invalidated_by_bound_inputs(protected_case, tmp_path, monkeypatch, change):
    trust, grant, body, inputs = protected_case
    pair = inputs("initial", ("update",))
    first = _run(trust, grant, pair)
    assert _status(first) == "staged", first
    if change == "mapping":
        mapping = tmp_path / excel_import.MAPPING_CSV.name
        mapping.write_bytes(excel_import.MAPPING_CSV.read_bytes() + b"\n")
        monkeypatch.setattr(excel_import, "MAPPING_CSV", mapping)
    elif change == "schema":
        schemas = tmp_path / "schemas"
        schemas.mkdir()
        for schema in excel_import.SCHEMA_DIR.glob("*.schema.json"):
            (schemas / schema.name).write_bytes(schema.read_bytes() + (b"\n" if schema.name == "hair.schema.json" else b""))
        monkeypatch.setattr(excel_import, "SCHEMA_DIR", schemas)
    elif change == "claims-absence":
        pair = (pair[0], None)
    elif change == "registry":
        trust = replace(trust, revision=2)
        body["revision"] = 2
        body["grants"] = [_grant_entry(replace(grant, registry_revision=2, grant_revision=2))]
        ps.publish_fixture_registry(trust, body)
    second = _run(trust, grant, pair)
    assert first["batch_id"] != second["batch_id"], second
    assert _status(second) == "not-staged-fixture-integrity-failure", second
    assert len(_active(trust)) == 1


@pytest.mark.parametrize("case", ["domain", "type", "field"])
def test_gg33_unsupported_mapping_does_not_stage(protected_case, case):
    trust, grant, _, inputs = protected_case

    def modify(kind, row):
        if case == "domain":
            row["domain"] = "KE9A"
        elif case == "type":
            row["record_type"] = "rule"
        else:
            row["fringe"] = "unsupported"

    result = _run(trust, grant, inputs(case, ("hair",), change=modify))
    assert _status(result) == "not-staged-blocking-outcomes-present", result
    assert not _active(trust)


def _lock_contender(trust, grant, pair, binding, result_queue):
    workbook, claims = pair
    result_queue.put(ps.run_locked_fixture(trust, grant.grant_id, workbook, binding, claims, timeout=0.1))


def test_gg33_lock_timeout_refuses_without_breaking_active_lock(protected_case):
    trust, grant, _, inputs = protected_case
    pair = inputs("contender", ("color",))
    trust.root.mkdir()
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue()
    worker = ctx.Process(target=_lock_contender, args=(trust, grant, pair, _manifest(), queue))
    try:
        with ps.root_lock(trust.root, 5):
            worker.start()
            refused = queue.get(timeout=30)
            assert _status(refused) is None and "timed out" in refused["governance_errors"][0]
            assert not _active(trust)
        worker.join(15)
        assert worker.exitcode == 0
        assert _status(_run(trust, grant, pair)) == "staged"
        assert (trust.root / ".gg3.lock").is_file()
    finally:
        if worker.is_alive():
            worker.terminate()
            worker.join(10)
        queue.close()
        queue.join_thread()

def test_gg33_legacy_cli_staging_cannot_write_to_protected_root(protected_case):
    trust, grant, _, inputs = protected_case
    pair = inputs("initial", ("update",))
    assert _status(_run(trust, grant, pair)) == "staged"
    with pytest.raises(excel_import.IngestError, match="protected staging root"):
        excel_import.run_import(pair[0], stage_dir=trust.root / "legacy", base_manifest=_manifest())
    assert len(_active(trust)) == 1
