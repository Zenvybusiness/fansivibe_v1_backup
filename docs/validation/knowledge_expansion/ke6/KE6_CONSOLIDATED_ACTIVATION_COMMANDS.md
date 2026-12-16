# KE6 consolidated 39-create signing and activation

This runbook activates the consolidated 39-create grant after founder/steward
approval. It preserves the existing registry grants and sealed batches.

Do not run it until the 39-record scope and its evidence limitations in
`KE6_CONSOLIDATED_FULL_REPORT.md` are explicitly approved. Replace the
provisional decision reference with the approved one. The config and the
registry body must carry the same reference.

## Values

```powershell
$repo = 'C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup'
$ke6 = "$repo\docs\validation\knowledge_expansion\ke6"
$consolidated = "$ke6\bulk_completed\consolidated"
$prep = 'C:\ProgramData\Fansivibe\gg3o3_prep'
$livePacket = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\registry\ke6_hair_staging.registry.json'
$liveRoot = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root'
$py = 'C:\Program Files\Python313\python.exe'
$Decision = 'DEC-046-PENDING'  # replace with the approved decision reference
if ($Decision -like '*PENDING') { throw 'founder/steward approval is required before proceeding' }
```

## 1. Administrator preflight (elevated)

Verify the installed revision-2 packet and read its actual grant set. Do not
assume the unsigned r2 candidate matches the live packet.

```powershell
$tool = "$repo\scripts\gg3_o3_windows\gg3_registry_tool.py"
$mod = (Get-Content "$prep\signing\config.normalized.json" -Raw | ConvertFrom-Json).rsa_modulus_hex
& $py $tool verify `
  --packet $livePacket `
  --modulus-hex $mod `
  --expect-root $liveRoot `
  --expect-registry-id 'KE6-HAIR-STAGING' `
  --expect-revision 2 `
  --expect-grant-id 'KE6-HAIR-STAGING-CREATE-G1' `
  --expect-base-digest 'e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30' `
  --expect-scope-count 7 `
  --kind create `
  --expect-scope-csv "$ke6\KE6_CREATE_SCOPE_READY.csv"
if ($LASTEXITCODE -ne 0) { throw 'live packet verification failed; stop' }
```

Verify the three selection pins against the live sealed 7-create batch:

```powershell
$pins = @(Get-Content "$consolidated\KE6_CONSOLIDATED_FULL_SELECTION_PINS.json" -Raw | ConvertFrom-Json)
if ($pins.Count -ne 3) { throw 'expected three pins' }
$batch = $pins[0].batch
if (@($pins | Where-Object { $_.batch -ne $batch }).Count -ne 0) { throw 'pin batches differ' }
foreach ($p in $pins) {
  $path = Join-Path $liveRoot "$batch\records\$($p.doc_id).json"
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "live record missing: $($p.doc_id)" }
  $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($hash -ne $p.digest) { throw "live pin digest mismatch: $($p.doc_id)" }
}
"verified $($pins.Count) live pins in batch $batch"
```

## 2. Administrator: stage tools, inputs and config (elevated)

The config has been prepared for the approval, so patch its decision reference
first. Then copy it over the prepared signing config after backing up the
revision-2 config.

```powershell
$cfgPath = "$consolidated\KE6_CONSOLIDATED_CONFIG_PROPOSED.psd1"
(Get-Content $cfgPath -Raw) -replace 'DEC-046-PENDING', $Decision | Set-Content -LiteralPath $cfgPath -Encoding UTF8
$applied = Import-PowerShellDataFile -LiteralPath $cfgPath
if ($applied.DecisionRef -ne $Decision) { throw 'decision reference was not applied' }

Copy-Item "$prep\signing\gg3o3_config.psd1" "$prep\signing\gg3o3_config.rev2.bak.psd1" -Force
Copy-Item "$prep\signing\registry.packet.json" "$prep\signing\registry.packet.rev2.bak.json" -Force
Copy-Item "$prep\signing\unsigned_registry_body.json" "$prep\signing\unsigned_registry_body.rev2.bak.json" -Force
Copy-Item $cfgPath "$prep\signing\gg3o3_config.psd1" -Force
```

Synchronize the edited tools and the five new consolidated inputs, then check
the unchanged base collection workbook:

```powershell
. "$repo\scripts\gg3_o3_windows\gg3o3_common.ps1"
Sync-PrepTools
Sync-PrepInputs $applied $consolidated
$collection = "$prep\inputs\KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx"
$h = (Get-FileHash -LiteralPath $collection -Algorithm SHA256).Hash.ToLowerInvariant()
if ($h -ne 'de09e04ef1a0bffbdb7a10706fed4e73ceb3e99ff49a809d901de7e114239b1b') { throw 'base collection workbook changed; stop' }
```

## 3. Administrator: build the merged revision-3 body (elevated)

This verifies the live packet, keeps its actual grants and batches, advances
every kept grant to registry revision 3, adds the 39-create B3 grant, and sets
the three pins. It refuses a pending decision, a base with existing selection or
supersession, or a pending base grant.

```powershell
& $py "$repo\scripts\gg3_o3_windows\prepare_consolidated_registry.py" `
  --base-packet $livePacket `
  --public-config "$prep\signing\config.normalized.json" `
  --decision-ref $Decision `
  --require-final-decision `
  --out "$consolidated\KE6_REGISTRY_R3_CONSOLIDATED_UNSIGNED.json" `
  --out-meta "$consolidated\KE6_REGISTRY_R3_CONSOLIDATED_UNSIGNED.meta.json"
if ($LASTEXITCODE -ne 0) { throw 'merged body build failed; stop' }
```

Hand off to the steward only after this succeeds.

## 4. Steward: sign the merged body

Run as `DESKTOP-44O4PBE\fansivibe_steward`. The procedure signs the exact merged
body, builds the packet, and runs `Assert-SignedRegistry`.

```powershell
$cert = Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.HasPrivateKey } | Select-Object -First 1
$cert | Format-List Subject,Thumbprint,NotAfter
$thumb = $cert.Thumbprint
& "$repo\scripts\gg3_o3_windows\steward_signing_procedure.ps1" `
  -ConfigPath "$prep\signing\gg3o3_config.psd1" `
  -OutDir "$prep\signing" `
  -Thumbprint $thumb `
  -BodyPath "$consolidated\KE6_REGISTRY_R3_CONSOLIDATED_UNSIGNED.json"
```

## 5. Administrator: install and start (elevated)

```powershell
& "$repo\scripts\gg3_o3_windows\gg3o3.ps1" -Role Admin -Action Install
& "$repo\scripts\gg3_o3_windows\gg3o3.ps1" -Role Admin -Action StartTask
```

## 6. Operator: protected dry-run (non-elevated)

```powershell
Set-Location "$prep\tools"
.\gg3o3.ps1 -Role Operator -Action DryRun
```

Return the dry-run `batch_id` for separate approval. Only after that approval:

```powershell
.\gg3o3.ps1 -Role Operator -Action Commit -PlanId '<approved_batch_id>'
```

## Notes

- The merged body keeps the live grants. If the live packet is create-only, the
  result is the create grant plus B3; if it contains the update grant, that grant
  is kept too.
- B2 (`KE6-HAIR-STAGING-CREATE-B2-G1`, `DEC-045-PENDING`) is not included. Its
  eight terms are covered by the B3 39-create grant.
- All grants in the merged body carry registry revision 3 because the installed
  bootstrap uses revision 3 and rejects a grant with a different revision.
- The three pins are parent selections, not new records. They must match the live
  sealed batch before signing.
- Do not run `Commit` before the dry-run plan is approved.
