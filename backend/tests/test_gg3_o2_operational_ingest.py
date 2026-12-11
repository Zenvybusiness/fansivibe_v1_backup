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
        peer.send_bytes(b"test")
        assert peer.recv_bytes(16)==b"done"
    authenticated = queue.get(timeout=10)
    assert authenticated == win._sid(), authenticated
    worker.join(10)
    assert not worker.is_alive()
