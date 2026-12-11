param([Parameter(Mandatory=$true)][string]$ConfigPath,[string]$OutDir)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$rows = Assert-ScopeCsv $cfg.ScopeCsvPath
$body = Get-RegistryBodyObject $cfg $rows
if(-not $OutDir){ $OutDir = Join-Path $env:TEMP 'gg3o3-package' }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$bodyPath = Join-Path $OutDir 'unsigned_registry_body.json'
$cfgPath = Join-Path $OutDir 'config.normalized.json'
$packetPath = [string]$cfg.SignedRegistryPacketPath
# Canonical bytes must be produced by gg3_registry_tool.py (same encoder as verifier)
$py = $cfg.PythonExe
$tool = Join-Path $PSScriptRoot 'gg3_registry_tool.py'
$tmpCfg = Join-Path $OutDir 'tool_config.json'
@{registry_id=$cfg.RegistryId;registry_revision=[int]$cfg.RegistryRevision;steward_sid=$cfg._StewardSid;operator_sid=$cfg._OperatorSids[0];root=$cfg.RootPath;grant=@{grant_id=$cfg.GrantId;grant_revision=[int]$cfg.GrantRevision;decision_ref=$cfg.DecisionRef;base_digest=$cfg.BaseDigest;valid_from=$cfg.ValidFrom;valid_until=$cfg.ValidUntil;revocation_ref=$cfg.RevocationRef;exclusions=@('review','publish','eligibility','release','schema-expansion')}} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $tmpCfg -Encoding UTF8
& $py $tool build-body --config $tmpCfg --scope-csv $cfg.ScopeCsvPath --out-body $bodyPath --out-meta (Join-Path $OutDir 'unsigned_registry_body.meta.json')
if($LASTEXITCODE -ne 0){ throw 'build-body failed' }
(Build-ConfigJson $cfg) | Set-Content -LiteralPath $cfgPath -Encoding UTF8
Write-Host "PREPARED unsigned body: $bodyPath"
Write-Host "PREPARED normalized config: $cfgPath"
Write-Host "SIDs: steward=$($cfg._StewardSid) writer=$($cfg._WriterSid) operators=$($cfg._OperatorSids -join ',')"
Write-Host "NEXT (approved steward, on controlled machine): sign EXACT bytes of unsigned body with RSA PKCS1v1.5 SHA-256 over domain 'Fansivibe GG3-O2 registry' + NUL + body bytes; produce raw signature file."
Write-Host "THEN: $py $tool make-packet --body $bodyPath --signature <steward_signature.bin> --out $packetPath"
Write-Host "THEN: $py $tool verify --packet $packetPath --modulus-hex $($cfg.StewardRsaModulusHex)"
Write-Host "STOP if any placeholder/approval/SID/path mismatch exists. No real R01 staging before verify-install passes."
