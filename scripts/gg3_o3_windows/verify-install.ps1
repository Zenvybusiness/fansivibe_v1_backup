param([Parameter(Mandatory=$true)][string]$ConfigPath)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$rows = Assert-ScopeCsv $cfg.ScopeCsvPath
$tool = Join-Path $PSScriptRoot 'gg3_registry_tool.py'
$py = $cfg.PythonExe

Write-Host '== Config/SIDs =='
Write-Host "steward=$($cfg._StewardSid) writer=$($cfg._WriterSid) operators=$($cfg._OperatorSids -join ',')"
Write-Host "scope_rows=$($rows.Count) base_digest=$($cfg.BaseDigest)"

Write-Host '== Paths =='
foreach($p in @($cfg.InstallRoot,$cfg.CodeRoot,$cfg.RootPath,(Split-Path -Parent $cfg.RegistryPath))){
  Write-Host "exists=$(Test-Path -LiteralPath $p) path=$p"
}
Need (Test-Path -LiteralPath $cfg.ScopeCsvPath) 'scope CSV missing'
Need (Test-Path -LiteralPath $cfg.RegistryPath) 'signed registry packet missing (steward-signed). stop.'
Need (Test-Path -LiteralPath (Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py')) 'installed runner missing'

Write-Host '== Registry packet verification =='
& $py $tool verify --packet $cfg.SignedRegistryPacketPath --modulus-hex $cfg.StewardRsaModulusHex --expect-root $cfg.RootPath --expect-registry-id $cfg.RegistryId --expect-revision $cfg.RegistryRevision --expect-grant-id $cfg.GrantId --expect-base-digest $cfg.BaseDigest --expect-scope-count 22 --expect-scope-csv $cfg.ScopeCsvPath
if($LASTEXITCODE -ne 0){ throw 'registry packet verification failed' }

Write-Host '== HKLM bootstrap contract =='
$v1='HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1'
$v1c='HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1Client'
Need (Test-Path $v1) 'missing HKLM v1'
Need (Test-Path $v1c) 'missing HKLM v1Client'
$cfgVal = (Get-ItemProperty -Path $v1 -Name Configuration).Configuration
$rk = (Get-ItemProperty -Path $v1 -Name ReceiptKey).ReceiptKey
$writerSid = (Get-ItemProperty -Path $v1c -Name WriterSid).WriterSid
Need ($cfgVal -is [string]) 'Configuration must be REG_SZ'
Need ($rk -is [byte[]] -or $rk -is [object[]]) 'ReceiptKey must be REG_BINARY'
Need ($writerSid -eq $cfg._WriterSid) 'v1Client WriterSid mismatch'
$j = $cfgVal | ConvertFrom-Json
$expectedKeys = @('format','registry','root','registry_id','revision','steward_sid','writer_sid','operators','rsa_modulus_hex')
Need ((($j.PSObject.Properties.Name | Sort-Object) -join ',') -eq (($expectedKeys | Sort-Object) -join ',')) "Configuration keys mismatch"
Need ($j.format -eq 'gg3-o2-installed-windows/1') 'Configuration.format mismatch'
Need ($j.writer_sid -eq $cfg._WriterSid) 'Configuration.writer_sid mismatch'
Need ($j.steward_sid -eq $cfg._StewardSid) 'Configuration.steward_sid mismatch'
Need ($j.registry -eq $cfg.RegistryPath) 'Configuration.registry mismatch'
Need ($j.root -eq $cfg.RootPath) 'Configuration.root mismatch'
Need ([int]$j.revision -eq [int]$cfg.RegistryRevision) 'Configuration.revision mismatch'

Write-Host '== Operational CLI surface =='
& $py (Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py') --help 2>&1 | Select-Object -First 5
Write-Host "expected commands: serve, dry-run, commit; args: --grant --workbook --claims --base [--plan]"

Write-Host '== Stop conditions =='
Write-Host 'Do not run dry-run/commit until writer task is running as writer SID, pipe is present, and an approved batch exists outside root/corpus. Do not stage real R01 before a successful authorized dry-run.'
