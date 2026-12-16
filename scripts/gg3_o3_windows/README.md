# GG3-O3 Windows package README (staging/protected KE6 operational launcher only)

This package prepares/verifies the **existing** GG3-O2 operational launcher (`backend/scripts/knowledge_ingest_operational.py` + `windows_ingest_broker.py` + `operational_ingest.py`). It does **not** rebuild architecture, does not stage real R01, and does not grant approvals.

## Contract (must match code)
- Broker server bootstrap (HKLM): `SOFTWARE\Fansivibe\KnowledgeIngestion\v1`
  - `Configuration` = REG_SZ JSON with exact keys: `format,registry,root,registry_id,revision,steward_sid,writer_sid,operators,rsa_modulus_hex`
  - `format` must be `gg3-o2-installed-windows/1`
  - `ReceiptKey` = REG_BINARY (>=32 bytes), protected (not readable by operator)
- Broker client bootstrap (HKLM): `SOFTWARE\Fansivibe\KnowledgeIngestion\v1Client`
  - `WriterSid` = REG_SZ (pinned writer SID)
- Registry packet file: canonical JSON `{"body":..., "signature":"<lowercase hex>"}` where signature is RSA PKCS#1 v1.5 SHA-256 over `Fansivibe GG3-O2 registry` + NUL + canonical JSON bytes of body.
- Operational CLI (actual): `python backend/scripts/knowledge_ingest_operational.py serve|dry-run|commit --grant <id> --workbook <xlsx> --claims <csv> --base <json> [--plan <batch_id for commit>]`
- Scope for GG3-O3 KE6 bulk updates: exact 21 rows from `KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv` (KE6/02_Hairstyles/term/update/term/hair).

## Files
- `gg3o3_config.example.psd1` - single config template (fill real approved values).
- `gg3o3.ps1` - role-separated orchestrator. `-Role Admin|Steward|Operator`, `-Action ...`; keeps the long install steps in one place.
- `gg3o3_common.ps1` - shared helpers for `gg3o3.ps1` (prep layout, baseline compare, ACL checks, receipt key, batch-logon right).
- `gg3_registry_tool.py` - canonical body/packet build + signature verification + scope checks (no secrets stored).
- `prepare_windows_package.ps1` - validates config/placeholders, resolves SIDs, builds unsigned canonical body from approved scope, emits exact steward-signing command.
- `install-acls.ps1` - applies resource-specific ACLs for registry key/file/root/code (Admin only). Does not weaken broker checks.
- `install-writer-task.ps1` - runs a one-time writer-identity startup probe with the supplied writer credential, then registers the on-demand writer broker task under that principal. The task is not battery-restricted, has no execution time limit, and is registered only after the configured Python runtime imports the broker dependencies and the writer can create the protected broker pipe.
- `verify-install.ps1` - validates package/config/HKLM/paths/CLI args/registry packet shape; runs non-destructive checks only.

## Wrapper runbook (corrected layout)
Shared prep root `C:\ProgramData\Fansivibe\gg3o3_prep` with `tools\` (trusted scripts), `inputs\` (pinned bytes), `signing\` (config + signed packet), `admin\` (receipt key, admins/SYSTEM only). The prepared config is `signing\gg3o3_config.psd1`.

1. Elevated Administrator, from `scripts/gg3_o3_windows`: `powershell -NoProfile -ExecutionPolicy Bypass -File .\gg3o3.ps1 -Role Admin -Action Provision`
2. Steward, in their own session (from `C:\ProgramData\Fansivibe\gg3o3_prep\tools`): `.\gg3o3.ps1 -Role Steward -Action Sign -Thumbprint <thumbprint>`
3. Elevated Administrator, from the repo: `.\\gg3o3.ps1 -Role Admin -Action Install` (syncs corrected tools to `gg3o3_prep\\tools`), then `-Action StartTask`
4. Operator, non-elevated, from `gg3o3_prep\tools`: `.\gg3o3.ps1 -Role Operator -Action DryRun`, then `-Action Commit -PlanId <approved plan>`

`Provision` creates the writer account if absent and never resets it; the receipt key is created once and reused on retries. `Install` syncs corrected tools to `gg3o3_prep\tools`, compares the prepared config against the trusted repo baseline (except the steward modulus), checks the grant window, copies code/packet, applies ACLs, writes HKLM bootstrap, runs the writer-identity startup probe, and re-registers the task. `Admin -Action SyncTools` performs only the tool sync. `StartTask` re-checks live ACLs, stops a stale broker instance, starts the task, waits up to 30 seconds for the broker named pipe and a `python.exe` process running `knowledge_ingest_operational.py serve`, and verifies that the process owner is the configured writer. Nothing stages data without an approved plan.

The configured `PythonExe` runs in isolated mode (`-I`), so broker packages must be in the **system** site-packages, not the invoking user's site. The installed app imports `fastapi`, `pydantic` and `jsonschema` at startup. The operator runs the installed runner directly; protected ACLs grant the operator read/execute on `CodeRoot`, and the client needs no registry/staging write access. If `StartTask` reports that the broker did not become ready, verify the runtime with:

```powershell
& 'C:\Program Files\Python313\python.exe' -I -c "import fastapi, pydantic, jsonschema; print('ok')"
```

Install the pinned packages into the system interpreter from an elevated terminal with `-m pip install --no-user fastapi==0.141.1 pydantic==2.13.4 jsonschema==4.26.0`.

## Safety / stop conditions
- Run no script as a normal operator when it requires Admin; stop on any placeholder/missing approval/SID/path mismatch.
- Do not place real update files before ACL+broker+dry-run verification passes.
- Do not store steward private key in repo or config. Receipt key is HKLM REG_BINARY only.
- Never modify ordinary Git workspace ACLs; install protected code copy to `CodeRoot` outside repo.
- If broker/config verification fails, do not start task/service and do not stage data.

See KE6_BULK_UPDATE_FOUNDER_APPROVAL.md in the KE6 validation directory for the live decision and commands. The writer task is on demand and requires the approved existing writer credentials.
