param(
  [Parameter(Mandatory=$true)][ValidateSet('Admin','Steward','Operator')][string]$Role,
  [Parameter(Mandatory=$true)][string]$Action,
  [string]$Thumbprint,
  [string]$PlanId,
  [string]$WorkDir,
  [string]$DatasetDir,
  [switch]$ResetConfig
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'gg3o3_common.ps1')

function Invoke-AdminProvision {
  Assert-Elevated
  Need ($null -ne $script:RepoRoot) 'Provision must run from the repository scripts/gg3_o3_windows directory'
  Need (Test-Path -LiteralPath $script:RepoConfig -PathType Leaf) 'repo baseline config missing'
  $cfg = Import-PowerShellDataFile -LiteralPath $script:RepoConfig
  Set-PrepAcls $cfg

  $writerName = ($cfg.WriterAccount -split '\\')[-1]
  if(-not (Get-LocalUser -Name $writerName -ErrorAction SilentlyContinue)){
    $pwd = Read-Host -AsSecureString "New password for local writer account $writerName"
    New-LocalUser -Name $writerName -Password $pwd -AccountNeverExpires -PasswordNeverExpires -Description 'Fansivibe GG3-O2 protected writer' | Out-Null
    Write-Host "Created local writer account: $writerName"
  } else {
    Write-Host "Writer account exists: $writerName"
  }
  $writerSid = Resolve-Sid $cfg.WriterAccount
  Grant-SeBatchLogonRight $writerSid

  Sync-PrepTools
  $srcDir = $DatasetDir
  if(-not $srcDir){ $srcDir = Join-Path $script:RepoRoot 'docs\validation\knowledge_expansion\ke6' }
  Sync-PrepInputs $cfg $srcDir

  if($ResetConfig -or -not (Test-Path -LiteralPath $script:ConfigPath -PathType Leaf)){
    Copy-Item -LiteralPath $script:RepoConfig -Destination $script:ConfigPath -Force
    Write-Host "Seeded prepared config: $script:ConfigPath"
  } else {
    Write-Host "Prepared config kept (use -ResetConfig to reseed): $script:ConfigPath"
  }

  Ensure-ReceiptKey (Join-Path $script:PrepAdmin 'receipt.key')

  Write-Host "Writer SID: $writerSid"
  Write-Host 'Provision complete. Next: Steward -Action Sign -Thumbprint <cert thumbprint>.'
}

function Invoke-AdminSyncTools {
  Assert-Elevated
  Sync-PrepTools
  Write-Host "Prepared tools synchronized: $script:PrepTools"
}

function Invoke-AdminInstall {
  Assert-Elevated
  Need ($null -ne $script:RepoRoot) 'Install must run from the repository scripts/gg3_o3_windows directory'
  Sync-PrepTools
  Need (Test-Path -LiteralPath $script:ConfigPath -PathType Leaf) 'prepared config missing; run Admin -Action Provision first'
  $cfg = Read-Config $script:ConfigPath
  Compare-ConfigBaseline $script:ConfigPath $script:RepoConfig
  $now = [DateTimeOffset]::UtcNow
  Need ($now -ge [DateTimeOffset]::Parse($cfg.ValidFrom) -and $now -lt [DateTimeOffset]::Parse($cfg.ValidUntil)) 'grant validity window is not active'
  Assert-ScopeCsv -Path $cfg.ScopeCsvPath -Config $cfg | Out-Null

  $prepPacket = [string]$cfg.SignedRegistryPacketPath
  Need (Test-Path -LiteralPath $prepPacket -PathType Leaf) 'signed packet missing; run Steward -Action Sign first'
  Assert-SignedRegistry $cfg $prepPacket

  $backend = Join-Path $script:RepoRoot 'backend'
  $codeParent = Split-Path -Parent $cfg.CodeRoot
  New-Item -ItemType Directory -Force -Path $cfg.InstallRoot,$cfg.CodeRoot,(Join-Path $codeParent 'docs'),(Split-Path -Parent $cfg.RegistryPath),(Split-Path -Parent $cfg.RootPath),(Split-Path -Parent $cfg.ConfigPath) | Out-Null
  Copy-Item -LiteralPath (Join-Path $backend 'app') -Destination $cfg.CodeRoot -Recurse -Force
  Copy-Item -LiteralPath (Join-Path $backend 'scripts') -Destination $cfg.CodeRoot -Recurse -Force
  Copy-Item -LiteralPath (Join-Path $script:RepoRoot 'docs\validation') -Destination (Join-Path $codeParent 'docs') -Recurse -Force
  New-Item -ItemType Directory -Force -Path $cfg.RootPath | Out-Null
  Copy-Item -LiteralPath $prepPacket -Destination $cfg.RegistryPath -Force

  & (Join-Path $PSScriptRoot 'install-acls.ps1') -ConfigPath $script:ConfigPath
  & (Join-Path $PSScriptRoot 'install-bootstrap.ps1') -ConfigPath $script:ConfigPath -ReceiptKeyFile (Join-Path $script:PrepAdmin 'receipt.key')

  if(Get-ScheduledTask -TaskName $cfg.TaskName -ErrorAction SilentlyContinue){
    Unregister-ScheduledTask -TaskName $cfg.TaskName -Confirm:$false
  }
  $cred = Get-Credential -UserName $cfg.WriterAccount -Message 'Writer credential (used only to register the on-demand task)'
  & (Join-Path $PSScriptRoot 'install-writer-task.ps1') -ConfigPath $script:ConfigPath -WriterCredential $cred
  & (Join-Path $PSScriptRoot 'verify-install.ps1') -ConfigPath $script:ConfigPath

  Assert-LiveBoundary $cfg
  Write-Host 'Install and live ACL checks complete. Next: Admin -Action StartTask.'
}

function Invoke-AdminStartTask {
  Assert-Elevated
  $cfg = Read-Config $script:ConfigPath
  Need ($null -ne (Get-ScheduledTask -TaskName $cfg.TaskName -ErrorAction SilentlyContinue)) 'task not registered; run Admin -Action Install first'
  Assert-LiveBoundary $cfg
  $runner = Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py'
  Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*$runner*serve*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Milliseconds 500
  $state = (Get-ScheduledTask -TaskName $cfg.TaskName).State
  if($state -ne 'Ready'){
    Stop-ScheduledTask -TaskName $cfg.TaskName -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
  }
  Start-ScheduledTask -TaskName $cfg.TaskName

  $pipeName = 'Fansivibe.KnowledgeIngestion.v1'
  $deadline = (Get-Date).AddSeconds(30)
  $proc = $null
  $pipe = $null
  do {
    Start-Sleep -Milliseconds 500
    $proc = Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -like '*knowledge_ingest_operational.py*serve*' } |
      Select-Object -First 1
    $pipe = Get-ChildItem -Path '\\.\pipe\' -ErrorAction SilentlyContinue |
      Where-Object { $_.Name -eq $pipeName } |
      Select-Object -First 1
    if($proc -and $pipe){ break }
  } while((Get-Date) -lt $deadline)

  if(-not $proc -or -not $pipe){
    $info = Get-ScheduledTaskInfo -TaskName $cfg.TaskName
    $state = (Get-ScheduledTask -TaskName $cfg.TaskName).State
    $events = Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TaskScheduler/Operational'; StartTime=(Get-Date).AddMinutes(-10)} -MaxEvents 10 -ErrorAction SilentlyContinue |
      Select-Object TimeCreated,Id,Message
    $detail = @("state=$state", ("lastResult=0x{0:X8}" -f [uint32]$info.LastTaskResult), "lastRun=$($info.LastRunTime)") +
      @($events | ForEach-Object { "[$($_.Id)] $($_.Message)" })
    $hint = switch([uint32]$info.LastTaskResult){
      0x80070569 { 'task logon type is not granted; re-run Admin -Action Install to grant SeBatchLogonRight and re-register' }
      0x8007052E { 'writer logon failed; re-register with the current writer credential' }
      0x8007010B { 'task start-in directory is not accessible to the writer' }
      1          { 'process exited during broker startup; run Admin -Action Install to exercise the writer startup probe and return its stderr' }
      default    { $null }
    }
    if($hint){ $detail += "hint=$hint" }
    Fail ("broker did not become ready`n" + ($detail -join "`n"))
  }

  $owner = Invoke-CimMethod -InputObject $proc -MethodName GetOwner
  Need ($owner.ReturnValue -eq 0) 'could not resolve the broker process owner'
  $who = "$($owner.Domain)\$($owner.User)"
  Need ($who -ieq $cfg.WriterAccount) "broker process owner $who differs from $($cfg.WriterAccount)"
  Write-Host "Broker ready. PID=$($proc.ProcessId) owner=$who pipe=$pipeName"
  Write-Host 'Next: Operator -Action DryRun (non-elevated).'
}

function Invoke-StewardSign {
  Need (-not [string]::IsNullOrWhiteSpace($Thumbprint)) 'Thumbprint is required'
  Need (Test-Path -LiteralPath $script:ConfigPath -PathType Leaf) 'prepared config missing; Admin -Action Provision first'
  $cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
  $rsa = [Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
  Need ($null -ne $rsa) 'steward certificate has no accessible RSA private key'
  try {
    $pc = $rsa.ExportParameters($false)
    Need (([BitConverter]::ToString($pc.Exponent)) -eq '01-00-01') 'RSA public exponent must be 65537'
    $modulus = ([BitConverter]::ToString($pc.Modulus) -replace '-','').ToLowerInvariant()
  } finally { $rsa.Dispose() }

  $text = Get-Content -LiteralPath $script:ConfigPath -Raw
  $sealed = [regex]::Replace($text, "(?m)^(\s*StewardRsaModulusHex\s*=\s*)'[^']*'", "`${1}'$modulus'")
  if($sealed -ne $text){ Set-Content -LiteralPath $script:ConfigPath -Value $sealed -Encoding UTF8 }
  $check = Import-PowerShellDataFile -LiteralPath $script:ConfigPath
  Need ([string]$check.StewardRsaModulusHex -eq $modulus) 'config modulus did not seal to the steward certificate'

  New-Item -ItemType Directory -Force -Path $script:PrepSigning | Out-Null
  & (Join-Path $PSScriptRoot 'steward_signing_procedure.ps1') -ConfigPath $script:ConfigPath -OutDir $script:PrepSigning -Thumbprint $Thumbprint
  Write-Host "Signed packet written: $(Join-Path $script:PrepSigning 'registry.packet.json')"
  Write-Host 'Next: Admin -Action Install.'
}

function Invoke-OperatorRun([string]$Mode) {
  Assert-NotElevated
  $cfg = Read-Config $script:ConfigPath
  foreach($k in 'UpdateWorkbookPath','ClaimsCsvPath','CollectionWorkbookPath'){
    Need ($cfg.ContainsKey($k)) "config missing $k"
  }
  foreach($p in @($cfg.ScopeCsvPath,$cfg.UpdateWorkbookPath,$cfg.ClaimsCsvPath,$cfg.CollectionWorkbookPath)){ Assert-InputHash $p $cfg }

  $work = $WorkDir
  if(-not $work){ $work = Join-Path $env:TEMP 'gg3o3_operator' }
  New-Item -ItemType Directory -Force -Path $work | Out-Null

  $runner = Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py'
  $emit = Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest.py'
  Test-OperatorClient $cfg.PythonExe $runner $emit

  $base = Join-Path $work 'base.json'
  & $cfg.PythonExe -I $emit $cfg.CollectionWorkbookPath --emit-base-manifest $base
  if($LASTEXITCODE -ne 0){ Fail 'base manifest emission failed' }
  $digest = (Get-Content -LiteralPath $base -Raw | ConvertFrom-Json).manifest_digest
  Need ($digest -eq $cfg.BaseDigest) 'base manifest digest differs from the approved base'

  $cli = @('-I',$runner,$Mode,'--grant',$cfg.GrantId,'--workbook',$cfg.UpdateWorkbookPath,'--claims',$cfg.ClaimsCsvPath,'--base',$base)
  if($Mode -eq 'commit'){
    Need (-not [string]::IsNullOrWhiteSpace($PlanId)) 'PlanId is required for commit'
    $cli += '--plan',$PlanId
  }
  & $cfg.PythonExe @cli
  if($LASTEXITCODE -ne 0){ Fail "operator $Mode failed" }
}

switch($Role){
  'Admin' {
    switch($Action){
      'Provision' { Invoke-AdminProvision }
      'SyncTools' { Invoke-AdminSyncTools }
      'Install'   { Invoke-AdminInstall }
      'StartTask' { Invoke-AdminStartTask }
      default     { Fail "unknown Admin action: $Action (Provision|SyncTools|Install|StartTask)" }
    }
  }
  'Steward' {
    switch($Action){
      'Sign'  { Invoke-StewardSign }
      default { Fail "unknown Steward action: $Action (Sign)" }
    }
  }
  'Operator' {
    switch($Action){
      'DryRun' { Invoke-OperatorRun 'dry-run' }
      'Commit' { Invoke-OperatorRun 'commit' }
      default  { Fail "unknown Operator action: $Action (DryRun|Commit)" }
    }
  }
}
