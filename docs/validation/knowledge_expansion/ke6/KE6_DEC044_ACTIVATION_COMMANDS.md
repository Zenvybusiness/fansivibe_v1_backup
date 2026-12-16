# KE6 DEC-044 signing and activation commands

Known values are filled in. The only placeholder is the steward certificate
thumbprint, which must be read under the steward principal. No command below has
been executed: signing needs the steward certificate and installation needs an
elevated administrator.

## Inputs

- Create config: `C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\docs\validation\knowledge_expansion\ke6\KE6_CREATE_CONFIG_PROPOSED.psd1`
- Merged r2 body: `C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\docs\validation\knowledge_expansion\ke6\KE6_REGISTRY_R2_MERGED_UNSIGNED.json` (SHA-256 `39320d61b9206f23964c8955f48803133fa54fd5f330c67f869243c8455e0435`)
- Prepared live config: `C:\ProgramData\Fansivibe\gg3o3_prep\signing\gg3o3_config.psd1`
- Packet output: `C:\ProgramData\Fansivibe\gg3o3_prep\signing\registry.packet.json`
- Repo tools: `C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\scripts\gg3_o3_windows`

## 1. Steward (as DESKTOP-44O4PBE\fansivibe_steward)

```powershell
$repo = 'C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup'
$thumb = (Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.HasPrivateKey } | Select-Object -First 1).Thumbprint
& "$repo\scripts\gg3_o3_windows\steward_signing_procedure.ps1" `
  -ConfigPath "$repo\docs\validation\knowledge_expansion\ke6\KE6_CREATE_CONFIG_PROPOSED.psd1" `
  -OutDir 'C:\ProgramData\Fansivibe\gg3o3_prep\signing' `
  -Thumbprint $thumb `
  -BodyPath "$repo\docs\validation\knowledge_expansion\ke6\KE6_REGISTRY_R2_MERGED_UNSIGNED.json"
```

This signs the exact merged r2 body and calls `Assert-SignedRegistry`, which now
selects the create grant by `GrantId` from the two-grant registry.

## 2. Administrator (elevated)

Back up the prepared config, then install the create config at the prepared path:

```powershell
Copy-Item 'C:\ProgramData\Fansivibe\gg3o3_prep\signing\gg3o3_config.psd1' 'C:\ProgramData\Fansivibe\gg3o3_prep\signing\gg3o3_config.update.bak.psd1'
Copy-Item 'C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\docs\validation\knowledge_expansion\ke6\KE6_CREATE_CONFIG_PROPOSED.psd1' 'C:\ProgramData\Fansivibe\gg3o3_prep\signing\gg3o3_config.psd1' -Force
& 'C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\scripts\gg3_o3_windows\gg3o3.ps1' -Role Admin -Action Install
& 'C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup\scripts\gg3_o3_windows\gg3o3.ps1' -Role Admin -Action StartTask
```

`Install` verifies the signed packet, the create scope/allocation manifest, the
unchanged ACL boundary and the baseline invariants, then refreshes bootstrap with
registry revision 2 and the same receipt key.

## 3. Operator (non-elevated, prepared tools)

```powershell
Set-Location 'C:\ProgramData\Fansivibe\gg3o3_prep\tools'
.\gg3o3.ps1 -Role Operator -Action DryRun
```

Return the dry-run `batch_id` for separate creation approval. Then, only after
that approval:

```powershell
.\gg3o3.ps1 -Role Operator -Action Commit -PlanId <approved_batch_id>
```

## Notes

- The update grant is retained in r2 (rebuilt at registry revision 2); the
  previous authorization is not revoked or replaced by the create grant.
- The receipt key, certificate, accounts and broker are reused.
- Existing sealed batches remain verifiable with the same receipt key.
- Do not run `Commit` before the dry-run plan is approved.
