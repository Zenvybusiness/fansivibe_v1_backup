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
- Scope for GG3-O3 KE6 R01: exact 22 rows from `GG3_O2_PROPOSED_KE6_UPDATE_SCOPE.csv` (KE6/02_Hairstyles/term/update/term/hair).

## Files
- `gg3o3_config.example.psd1` - single config template (fill real approved values).
- `gg3_registry_tool.py` - canonical body/packet build + signature verification + scope checks (no secrets stored).
- `prepare_windows_package.ps1` - validates config/placeholders, resolves SIDs, builds unsigned canonical body from approved scope, emits exact steward-signing command.
- `install-acls.ps1` - applies resource-specific ACLs for registry key/file/root/code (Admin only). Does not weaken broker checks.
- `install-writer-task.ps1` - registers Scheduled Task for writer broker (`serve`) under dedicated writer principal.
- `verify-install.ps1` - validates package/config/HKLM/paths/CLI args/registry packet shape; runs non-destructive checks only.

## Safety / stop conditions
- Run no script as a normal operator when it requires Admin; stop on any placeholder/missing approval/SID/path mismatch.
- Do not place real R01 files before ACL+broker+dry-run verification passes.
- Do not store steward private key in repo or config. Receipt key is HKLM REG_BINARY only.
- Never modify ordinary Git workspace ACLs; install protected code copy to `CodeRoot` outside repo.
- If broker/config verification fails, do not start task/service and do not stage data.
