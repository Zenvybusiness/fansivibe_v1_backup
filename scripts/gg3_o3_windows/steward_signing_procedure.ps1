param([Parameter(Mandatory=$true)][string]$ConfigPath,[Parameter(Mandatory=$true)][string]$OutDir)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$rows = Assert-ScopeCsv $cfg.ScopeCsvPath
$tool = Join-Path $PSScriptRoot 'gg3_registry_tool.py'
$py = $cfg.PythonExe
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$body = Join-Path $OutDir 'unsigned_registry_body.json'
$meta = Join-Path $OutDir 'unsigned_registry_body.meta.json'
$tmpCfg = Join-Path $OutDir 'tool_config.json'
@{registry_id=$cfg.RegistryId;registry_revision=[int]$cfg.RegistryRevision;steward_sid=$cfg._StewardSid;operator_sid=$cfg._OperatorSids[0];root=$cfg.RootPath;grant=@{grant_id=$cfg.GrantId;grant_revision=[int]$cfg.GrantRevision;decision_ref=$cfg.DecisionRef;base_digest=$cfg.BaseDigest;valid_from=$cfg.ValidFrom;valid_until=$cfg.ValidUntil;revocation_ref=$cfg.RevocationRef;exclusions=@('review','publish','eligibility','release','schema-expansion')}} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $tmpCfg -Encoding UTF8
& $py $tool build-body --config $tmpCfg --scope-csv $cfg.ScopeCsvPath --out-body $body --out-meta $meta
if($LASTEXITCODE -ne 0){ throw 'build-body failed' }
$hash = (Get-FileHash -LiteralPath $body -Algorithm SHA256).Hash.ToLower()
Write-Host "UNSIGNED_BODY=$body"
Write-Host "SHA256=$hash"
Write-Host "SIGN_ON_APPROVED_STEWARD_MACHINE_ONLY (private key never enters repo):"
Write-Host "  openssl pkeyutl -sign -inkey <STEWARD_PRIVATE_KEY.pem> -pkeyopt digest:sha256 -pkeyopt rsa_padding_mode:pkcs1 -in $body -out $OutDir\registry.sig.bin"
Write-Host "  $py $tool make-packet --body $body --signature $OutDir\registry.sig.bin --out $OutDir\registry.packet.json"
Write-Host "  $py $tool verify --packet $OutDir\registry.packet.json --modulus-hex $($cfg.StewardRsaModulusHex) --expect-root $($cfg.RootPath) --expect-registry-id $($cfg.RegistryId) --expect-revision $($cfg.RegistryRevision) --expect-grant-id $($cfg.GrantId) --expect-base-digest $($cfg.BaseDigest) --expect-scope-count 22 --expect-scope-csv $($cfg.ScopeCsvPath)"
