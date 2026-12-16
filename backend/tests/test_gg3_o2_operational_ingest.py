"""Isolated GG3-O2 tests. No installed bootstrap, live grant or R01 staging."""

from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
import json
import sys
import traceback
from threading import Thread
from time import sleep
from queue import Queue

import pytest

from app.data.ffo import corpus, operational_ingest as op, staging_governance as gg
from app.data.ffo import windows_ingest_broker as win
from tests.test_ffo_excel_import import (
    _claims_file, _manifest, _row, _update_row, build_workbook, contract, corpus_docs, full_sheets,
)


# Disposable RSA test credential, scoped to this module and never installed.
RSA_N = int("ea4e29db055b58f8d412f71ba51ac6a38e9589e0ed35151042f403b3ff64515e3d33d03f7dfa53e7fb1ccca6bde4bd9301934f68e2e7e1caae7729db411d5cb7257db26f429b7e14c045252db6ef3148682fd5f538a17df7c07e0fb4705f1a91af1f5f66959530198a75b88e08e45e4521e3add08262506f36638cb0d7446d735ed64ed282cc8ac1656e4f5c286d89b547b4a25d9d1e87c6dac330103f8374a8fc3d2cff9917a642827c6c2c0c30b8a99c4fa06e8f7c8d0f020a4c659554c097228761cbb4a84023593bd1d000d6a34c939ce3043085042974922c51881aa73eed1beab35e7bc55fd54364f70d598e8a38e537e051334fd5a19a983a96b02755", 16)
RSA_D = int("0dd8e1bb5fca816c6f3d7c5cd0b9fa3701ff0f74d0c006dc7d007bd4359f41a47951d318602dc7ab59995ef4e9c5c223152aeb6758faf84aa8b097de2d2fd0376e0aa032d81e6569fcdfa3ee058b86ff99a75e148dd769764214e6810a4a6c966336f8f0909d8e5d56b954acbc3f76dcccbf191a236283bb6c324a4721e9c432ba2fbbc67ab7855d7abb3d4bd9b8bd761d598352e1092592a1144df4e98df08df35aab771a39cef07a9e8b3580d0cfe7b0b294bff45efaea4d822dae0def4b453c4f7b100729abf5a2ed838c531bb25a8ce8db192f6c7b7022a26545e2f9fcb5d20d29d2deb146f93196d62813a2d8d0c767893226353698a31e4a31f018b1ef", 16)
STEWARD = "S-1-5-21-1-2-3-101"
WRITER = "S-1-5-21-1-2-3-102"
OPERATOR = "S-1-5-21-1-2-3-103"


def sign(body):
    digest = op.SHA256_INFO + op.sha256(b"Fansivibe GG3-O2 registry\x00" + gg.encode(body)).digest()
    size = RSA_N.bit_length() // 8
    padded = b"\x00\x01" + b"\xff" * (size - len(digest) - 3) + b"\x00" + digest
    signature = pow(int.from_bytes(padded, "big"), RSA_D, RSA_N).to_bytes(size, "big")
    return gg.encode({"body":body, "signature":signature.hex()})


@pytest.fixture
def isolated(tmp_path, contract, corpus_docs):
    root = tmp_path / "operational-drafts"
    root.mkdir()
    trust = op.Installation(tmp_path / "signed.json", root, "isolated-update-registry", 1,
                            STEWARD, WRITER, (OPERATOR,), RSA_N, b"isolated-test-receipt-key-not-live")
    base = _manifest()
    now = datetime.now(timezone.utc)
    target = "term-hair-buzz"
    scope = gg.Scope("KE6","02_Hairstyles","term","update","term","hair",target)
    grant = gg.FixtureGrant(trust.registry_id,1,"isolated-hair-updates",1,"DEC-042/test",
                            STEWARD,OPERATOR,base["manifest_digest"],str(root),now-timedelta(days=1),
                            now+timedelta(days=1),"fixture-revocation",(scope,),(),
                            format="gg3-o2-update-grant/1")
    entry = asdict(grant)
    for key in ("valid_from","valid_until"):
        entry[key] = entry[key].isoformat()
    body = {"format":op.REGISTRY_FORMAT,"id":trust.registry_id,"revision":1,"steward":STEWARD,
            "root":str(root),"grants":[entry],"selection":[],"supersession":[]}
    trust.registry.write_bytes(sign(body))
    row = _update_row("02_Hairstyles",contract,corpus_docs,"KE2-COLL-9800",{"canonical":"hair-buzz"},
                      domain="KE6",record_type="term",construction="Isolated GG3-O2 test construction.")
    evidence = _row("15_Evidence",contract,collection_record_id="KE2-COLL-9801",operation="create",
                    evidence_id="EV-9800",source_title="Isolated source",source_type="INDUSTRY",
                    locator="https://example.org/fixture",accessed_section="Fixture section",
                    collection_status="collected",validation_status="not-run",review_status="not-reviewed")
    wb = build_workbook(tmp_path/"fixture.xlsx",full_sheets(contract,{"02_Hairstyles":[row],"15_Evidence":[evidence]}))
    claims = _claims_file(tmp_path,[["o2-test",target,"construction","Isolated test observation.",
                                    "limited","EV-9800","Fixture condition","Fixture limitations","Fixture uncertainty","attach"]])
    return trust, body, grant, (wb.read_bytes(),claims.read_bytes(),gg.encode(base))


def invoke(isolated, action="dry-run", plan=None, caller=OPERATOR):
    trust, _, grant, inputs = isolated
    return op._run_verified(trust, caller, {"action":action,"plan":plan,"grant":grant.grant_id}, *inputs)


def test_authorized_dry_commit_retry_and_isolation(isolated):
    trust, _, _, _ = isolated
    preview = invoke(isolated)
    assert preview.get("dry_run",{}).get("status") == "authorized-dry-run", preview
    assert preview["staged"] is None
    assert {p.name for p in trust.root.iterdir()} == {".gg3.lock"}
    plan = preview["batch_id"]
    assert preview["plan"]["format"] == "gg3-o2-update-plan/1"
    denied = invoke(isolated, "commit", "0"*64)
    assert "confirmed plan differs" in denied["governance_errors"][0], denied
    accepted = invoke(isolated, "commit", plan)
    assert accepted["staged"]["status"] == "staged", accepted
    assert invoke(isolated,"commit",plan)["staged"]["status"] == "existing"
    final = trust.root / plan
    doc = json.loads((final/"records/term-hair-buzz.json").read_bytes())
    audit = json.loads((final/"commit.json").read_bytes())["body"]
    assert audit["operator_sid"] == OPERATOR and audit["decision_ref"] == "DEC-042/test"
    assert audit["accepted_utc"]
    base = {d["doc_id"]:d for d in corpus.load_documents()}
    candidate = corpus.build_index(list((base|{doc["doc_id"]:doc}).values()))
    assert doc["status"] == "draft" and not corpus.is_customer_evidence(doc,candidate)
    assert corpus.customer_canonical_index(candidate) == corpus.customer_canonical_index(corpus.build_index(list(base.values())))
    (final/"records/term-hair-buzz.json").write_bytes(b"{}")
    tampered = invoke(isolated,"commit",plan)
    assert tampered["staged"] is None and tampered["governance_errors"]


@pytest.mark.parametrize("case", ["untrusted-bootstrap","wrong-operator","wrong-registry","wrong-root",
                                 "missing-grant","revoked","out-of-scope","stale-base","untrusted-signature"])
def test_fail_closed(case, isolated):
    trust, body, grant, inputs = isolated
    caller = OPERATOR
    expected = {
        "untrusted-bootstrap":"invalid protected", "wrong-operator":"allowlist", "wrong-registry":"installation pins",
        "wrong-root":"installation pins", "missing-grant":"grant is missing", "revoked":"inactive",
        "out-of-scope":"scope missing", "stale-base":"current full base", "untrusted-signature":"signature failed",
    }[case]
    if case == "untrusted-bootstrap":
        trust = replace(trust, receipt_key=b"bad")
    elif case == "wrong-operator":
        caller = "S-1-5-21-1-2-3-999"
    elif case == "wrong-registry":
        body["id"] = "other"
    elif case == "wrong-root":
        body["root"] = str(trust.root.parent)
    elif case == "missing-grant":
        body["grants"] = []
    elif case == "revoked":
        body["grants"][0]["revoked"] = True
    elif case == "out-of-scope":
        body["grants"][0]["scopes"][0]["doc_id"] = "term-hair-crew-cut"
    elif case == "stale-base":
        from hashlib import sha256
        manifest = json.loads(inputs[2])
        manifest.pop("manifest_digest")
        manifest["records"] = {}
        manifest["manifest_digest"] = sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        body["grants"][0]["base_digest"] = manifest["manifest_digest"]
        inputs = (*inputs[:2], gg.encode(manifest))
    raw = sign(body)
    if case == "untrusted-signature":
        signed = json.loads(raw)
        width = len(signed["signature"])
        signed["signature"] = "0"*width
        raw = gg.encode(signed)
    trust.registry.write_bytes(raw)
    result = invoke((trust,body,grant,inputs), caller=caller)
    assert not result.get("dry_run"), result
    errors = result.get("governance_errors", []) + [e for r in result.get("records",[]) for e in r["errors"]]
    assert any(expected in error for error in errors), result
    assert not any(op.ps.BATCH_ID.fullmatch(p.name) for p in trust.root.iterdir())


def test_acl_script_allows_parent_write_but_rejects_boundary_changes():
    assert "Require-Acl 'parent' $parent $systemOwners 0x100D0040 $null $false $true" in win.ACL_SCRIPT
    assert "0x500D0040" not in win.ACL_SCRIPT
    assert "[System.Security.AccessControl.PropagationFlags]::InheritOnly" in win.ACL_SCRIPT
    assert "ACL_MODIFY:$label" in win.ACL_SCRIPT


@pytest.mark.skipif(sys.platform != "win32", reason="Windows registry security descriptors")
def test_registry_acl_probe_uses_path_not_literal_path():
    start = win.ACL_SCRIPT.index("function Require-Acl")
    end = win.ACL_SCRIPT.index("$bootstrap =", start)
    script = "$ErrorActionPreference = 'Stop'\n"
    script += "$trustedInstaller = 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'\n"
    script += win.ACL_SCRIPT[start:end]
    script += """
$key = 'Registry::HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft'
$owner = (Get-Acl -Path $key).GetOwner([System.Security.Principal.SecurityIdentifier]).Value
Require-Acl 'probe' $key @($owner) 0 $null $false
"""
    assert "if (-not $acl)" in win.ACL_SCRIPT
    completed = win.subprocess.run(
        ["powershell", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stderr


def test_acl_reason_is_specific_and_safe():
    assert win._acl_reason("") == "ACL_UNKNOWN"
    assert win._acl_reason("noise ACL_READ:code tail") == "ACL_READ:code"


def test_check_acl_reports_reason_without_paths_or_powershell_text(monkeypatch):
    class Kernel:
        pass

    def fake_function(library, name, parameters, result=None):
        def get_system_directory(buffer, length):
            buffer.value = r"C:\Windows\System32"
            return len(buffer.value)
        return get_system_directory

    monkeypatch.setattr(win, "_native", lambda: (Kernel(), None))
    monkeypatch.setattr(win, "_function", fake_function)
    failed = win.subprocess.CompletedProcess([], 1, "", r"C:\secret\path ACL_MODIFY:parent")
    monkeypatch.setattr(win.subprocess, "run", lambda *args, **kwargs: failed)
    with pytest.raises(gg.GovernanceError) as error:
        win._check_acl({"writer": WRITER})
    message = str(error.value)
    assert "ACL_MODIFY:parent" in message
    assert "secret" not in message


@pytest.mark.skipif(sys.platform != "win32", reason="Native Windows broker transport")
def test_native_local_pipe_authenticates_actual_client_token(tmp_path, monkeypatch):
    monkeypatch.setattr(win,"PIPE",win.PIPE+"."+op.sha256(str(tmp_path).encode()).hexdigest()[:16])
    queue = Queue()
    def server():
        try:
            with win._accept((win._sid(),)) as connection:
                assert connection.recv_bytes(8)==b"test"
                queue.put(win._sid(pipe=connection.fileno()))
                connection.send_bytes(b"done")
        except BaseException:
            queue.put(traceback.format_exc())
    worker = Thread(target=server,daemon=True)
    worker.start()
    for attempt in range(50):
        try:
            peer = win._connect()
            break
        except FileNotFoundError:
            sleep(.02)
    else:
        pytest.fail(f"native fixture pipe failed to open: {list(queue.queue)}")
    with peer:
        assert win._pipe_owner(peer.fileno()) == win._sid()
        peer.send_bytes(b"test")
        assert peer.recv_bytes(16)==b"done"
    authenticated = queue.get(timeout=10)
    assert authenticated == win._sid(), authenticated
    worker.join(10)
    assert not worker.is_alive()


def _create_scope(doc_id="term-hair-classic-side-part"):
    return gg.Scope("KE6","02_Hairstyles","term","create","term","hair",doc_id)


def _allocation(doc_id="term-hair-classic-side-part", canonical="hair-classic-side-part",
                family="parted", name="Classic side part", **over):
    values = dict(scope=_create_scope(doc_id), proposed_label=name, canonical_id=canonical,
                  name=name, aliases=(), status="reserved", parent=None, family=family,
                  hair_profile_json=json.dumps({
                      "family":family,"construction_class":"cut_and_finish",
                      "construction":{"regions":{"front":{"length":"retained"}}},
                      "variation_axes":["regional_length"],
                      "claim_references":[{"doc_id":"rule-hairstyle-classic-natural-side-part-profile",
                                           "revision":1,"claim_id":"classic-natural-side-part-profile",
                                           "role":"construction","essential":True}]}))
    values.update(over)
    return gg.Allocation(**values)


def _create_authority(root, base_digest, allocations, scopes=None):
    now = datetime.now(timezone.utc)
    scopes = tuple(a.scope for a in allocations) if scopes is None else tuple(scopes)
    grant = gg.FixtureGrant("isolated-create-registry",1,"isolated-hair-creates",1,"DEC-042/create",
                            STEWARD,OPERATOR,base_digest,str(root),now-timedelta(days=1),
                            now+timedelta(days=1),"fixture-revocation",scopes,tuple(allocations),
                            format="gg3-o2-update-grant/1")
    return gg.OperationalUpdateAuthority("isolated-create-registry",STEWARD,OPERATOR,root,grant,(),"registry-binding")


def test_operational_create_authority_accepts_exact_allocation(tmp_path):
    root = tmp_path/"create-root"; root.mkdir()
    base = "a"*64
    allocation = _allocation()
    authority = _create_authority(root, base, (allocation,))
    assert authority.verify(base).allocations == (allocation,)


@pytest.mark.parametrize("case", ["fixture-id","missing-allocation","mixed","wrong-shape","consumed","no-profile","duplicate"])
def test_operational_create_authority_rejects_inexact(case, tmp_path):
    root = tmp_path/"create-root"; root.mkdir()
    base = "a"*64
    allocations = (_allocation(),)
    scopes = None
    if case == "fixture-id":
        allocations = (_allocation(canonical="test-hair-x"),)
    elif case == "missing-allocation":
        allocations = (); scopes = (_create_scope(),)
    elif case == "mixed":
        scopes = (_create_scope(), gg.Scope("KE6","02_Hairstyles","term","update","term","hair","term-hair-buzz"))
    elif case == "wrong-shape":
        allocations = (_allocation(scope=gg.Scope("KE6","03_Beard_Grooming","term","create","term","hair","term-hair-classic-side-part")),)
    elif case == "consumed":
        allocations = (_allocation(status="consumed"),)
    elif case == "no-profile":
        allocations = (_allocation(hair_profile_json=None),)
    elif case == "duplicate":
        allocations = (_allocation(), _allocation())
    authority = _create_authority(root, base, allocations, scopes)
    with pytest.raises(gg.GovernanceError):
        authority.verify(base)


def test_prepare_uses_real_ids_only_for_operational_authority(tmp_path):
    root = tmp_path/"prep-root"; root.mkdir()
    base = "b"*64
    allocation = _allocation()
    authority = _create_authority(root, base, (allocation,))
    allocations, _, _ = gg.prepare(authority, [], base)
    assert allocations == {(allocation.scope.domain, allocation.scope.sheet, allocation.name): allocation}

    now = datetime.now(timezone.utc)
    fixture_grant = gg.FixtureGrant("isolated-fixture",1,"isolated-fixture",1,"DEC-042/fixture",
                                    STEWARD,OPERATOR,base,str(root),now-timedelta(days=1),
                                    now+timedelta(days=1),"fixture-revocation",(allocation.scope,),(allocation,))
    fixture_authority = gg.FixtureAuthority("isolated-fixture",STEWARD,OPERATOR,root,fixture_grant)
    with pytest.raises(gg.GovernanceError, match="invalid fixture allocation"):
        gg.prepare(fixture_authority, [], base)


@pytest.fixture
def create_isolated(tmp_path, contract, corpus_docs):
    root = tmp_path/"operational-creates"; root.mkdir()
    trust = op.Installation(tmp_path/"signed.json", root, "isolated-create-registry", 1,
                            STEWARD, WRITER, (OPERATOR,), RSA_N, b"isolated-test-receipt-key-not-live")
    base = _manifest()
    now = datetime.now(timezone.utc)
    allocation = _allocation()
    grant = gg.FixtureGrant(trust.registry_id,1,"isolated-hair-creates",1,"DEC-042/create",
                            STEWARD,OPERATOR,base["manifest_digest"],str(root),now-timedelta(days=1),
                            now+timedelta(days=1),"fixture-revocation",(allocation.scope,),(allocation,),
                            format="gg3-o2-update-grant/1")
    entry = asdict(grant)
    for key in ("valid_from","valid_until"):
        entry[key] = entry[key].isoformat()
    body = {"format":op.REGISTRY_FORMAT,"id":trust.registry_id,"revision":1,"steward":STEWARD,
            "root":str(root),"grants":[entry],"selection":[],"supersession":[]}
    trust.registry.write_bytes(sign(body))
    row = _row("02_Hairstyles",contract,collection_record_id="KE2-COLL-9900",operation="create",
               domain="KE6",record_type="term",proposed_new_identity=allocation.proposed_label,
               display_name=allocation.name,construction="Isolated create construction.",
               collection_status="collected",validation_status="not-run",review_status="not-reviewed")
    evidence = _row("15_Evidence",contract,collection_record_id="KE2-COLL-9901",operation="create",
                    evidence_id="EV-9900",source_title="Isolated create source",source_type="INDUSTRY",
                    locator="https://example.org/create",accessed_section="Create section",
                    collection_status="collected",validation_status="not-run",review_status="not-reviewed")
    wb = build_workbook(tmp_path/"create.xlsx",full_sheets(contract,{"02_Hairstyles":[row],"15_Evidence":[evidence]}))
    claims = _claims_file(tmp_path,[["o2-create",allocation.scope.doc_id,"construction","Isolated create observation.",
                                    "limited","EV-9900","Fixture condition","Fixture limitations","Fixture uncertainty","attach"]])
    return trust, body, grant, (wb.read_bytes(),claims.read_bytes(),gg.encode(base))


def test_operational_create_dry_commit_retry(create_isolated):
    trust, _, _, _ = create_isolated
    preview = invoke(create_isolated)
    assert preview.get("dry_run",{}).get("status") == "authorized-dry-run", preview
    assert preview["staged"] is None
    plan = preview["batch_id"]
    accepted = invoke(create_isolated, "commit", plan)
    assert accepted["staged"]["status"] == "staged", accepted
    assert invoke(create_isolated,"commit",plan)["staged"]["status"] == "existing"
    final = trust.root / plan
    doc = json.loads((final/"records/term-hair-classic-side-part.json").read_bytes())
    assert doc["status"] == "draft"
    assert doc["canonical_id"] == "hair-classic-side-part"
    assert doc["payload"]["style"] == "Classic side part"
    assert doc["payload"]["profile"]["family"] == "parted"
    audit = json.loads((final/"commit.json").read_bytes())["body"]
    assert ("hair","classic side part") in {tuple(x) for x in audit["reservations"]}


def _grant_entry(grant):
    entry = asdict(grant)
    for key in ("valid_from","valid_until"):
        entry[key] = entry[key].isoformat()
    return entry


def test_registry_revision_transition_keeps_update_grant_and_receipts(create_isolated):
    trust, _, create_grant, inputs = create_isolated
    plan = invoke(create_isolated)["batch_id"]
    assert invoke(create_isolated, "commit", plan)["staged"]["status"] == "staged"

    now = datetime.now(timezone.utc)
    base = json.loads(inputs[2])
    update_scope = gg.Scope("KE6","02_Hairstyles","term","update","term","hair","term-hair-buzz")
    update_grant = gg.FixtureGrant(trust.registry_id,2,"isolated-hair-updates",1,"DEC-042/update",
                                  STEWARD,OPERATOR,base["manifest_digest"],str(trust.root),
                                  now-timedelta(days=1),now+timedelta(days=1),"rev-update",
                                  (update_scope,),(),format="gg3-o2-update-grant/1")
    create_grant = replace(create_grant, registry_revision=2)
    body = {"format":op.REGISTRY_FORMAT,"id":trust.registry_id,"revision":2,"steward":STEWARD,
            "root":str(trust.root),"grants":[_grant_entry(update_grant),_grant_entry(create_grant)],
            "selection":[],"supersession":[]}
    trust2 = replace(trust, revision=2)
    trust2.registry.write_bytes(sign(body))
    binding = gg.digest(trust2.registry.read_bytes())

    for grant in (update_grant, create_grant):
        authority = op._authority(trust2, body, binding, OPERATOR, grant.grant_id, (), base)
        assert authority.grant.grant_id == grant.grant_id

    batches = op.ps._committed(trust2.root, trust2.receipt_key,
                               commit_format=op.COMMIT_FORMAT, manifest_format=op.MANIFEST_FORMAT)
    assert plan in batches

    retry = invoke((trust2, body, create_grant, inputs), "commit", plan)
    assert (retry["staged"] or {}).get("status","").startswith("not-staged"), retry
    assert retry["governance_errors"], retry
    assert [p.name for p in trust2.root.iterdir() if op.ps.BATCH_ID.fullmatch(p.name)] == [plan]


def test_create_grant_cannot_authorize_an_unallocated_record(create_isolated):
    trust, body, grant, inputs = create_isolated
    other = _allocation(doc_id="term-hair-other-style", canonical="hair-other-style", name="Other style")
    grant2 = replace(grant, scopes=(other.scope,), allocations=(other,))
    body2 = {**body, "grants": [_grant_entry(grant2)]}
    trust.registry.write_bytes(sign(body2))
    result = invoke((trust, body2, grant2, inputs))
    assert not result.get("dry_run"), result
    errors = [e for r in result.get("records", []) for e in r["errors"]]
    assert any("create requires a matching fixture allocation" in e for e in errors), result


def _rule_allocation(doc_id="rule-hairstyle-test-operational", name="Test operational rule"):
    return gg.Allocation(scope=gg.Scope("KE6", "13_Rules", "rule", "create", "rule", "hair", doc_id),
                         proposed_label=name, canonical_id=None, name=name, aliases=(), status="reserved",
                         parent=None, family=None, hair_profile_json=None)


def test_operational_rule_allocation_is_exact(tmp_path):
    root = tmp_path / "rule-root"
    root.mkdir()
    base = "c" * 64
    allocation = _rule_allocation()
    authority = _create_authority(root, base, (allocation,))
    assert authority.verify(base).allocations == (allocation,)
    allocations, _, _ = gg.prepare(authority, [], base)
    assert allocations[(allocation.scope.domain, allocation.scope.sheet, allocation.name)] == allocation

    with pytest.raises(gg.GovernanceError):
        _create_authority(root, base, (replace(allocation, canonical_id="hair-something"),)).verify(base)


@pytest.mark.parametrize("kind", ["rule", "color-term", "relationship"])
def test_operational_supported_shapes_across_domains(kind, tmp_path):
    if kind == "rule":
        allocation = _rule_allocation()
    elif kind == "color-term":
        allocation = gg.Allocation(scope=gg.Scope("KE8", "04_Colors_Palettes", "color", "create", "term", "color", "term-color-general-test"),
                                   proposed_label="General test color", canonical_id="color-general-test",
                                   name="General test color", aliases=(), status="reserved", parent=None,
                                   family=None, hair_profile_json=None)
    else:
        allocation = gg.Allocation(scope=gg.Scope("KE6", "14_Relationships", "relationship", "create", "relationship", "hair", "rel-general-test"),
                                   proposed_label="General test relation", canonical_id=None,
                                   name="General test relation", aliases=(), status="reserved", parent=None,
                                   family=None, hair_profile_json=None)
    root = tmp_path / "shape-root"
    root.mkdir()
    base = "d" * 64
    authority = _create_authority(root, base, (allocation,))
    assert authority.verify(base).allocations == (allocation,)
    allocations, _, _ = gg.prepare(authority, [], base)
    assert len(allocations) == 1
