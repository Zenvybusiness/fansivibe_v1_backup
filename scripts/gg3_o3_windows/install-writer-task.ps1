param([Parameter(Mandatory=$true)][string]$ConfigPath,[Parameter(Mandatory=$true)][PSCredential]$WriterCredential)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'gg3o3_common.ps1')
$cfg = Read-Config $ConfigPath
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
Need ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'run install-writer-task.ps1 as Administrator'

$runner = Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py'
Need (Test-Path -LiteralPath $runner) "installed runner missing: $runner (copy protected code to CodeRoot first)"
$py = $cfg.PythonExe

$probe = & $py -I $runner --help 2>&1
Need ($LASTEXITCODE -eq 0) "configured Python runtime cannot import the installed broker: $probe"

Need ((Resolve-Sid $WriterCredential.UserName) -eq $cfg._WriterSid) 'scheduled-task credentials must match the approved writer SID'
Grant-SeBatchLogonRight $cfg._WriterSid
Assert-SignedRegistry $cfg $cfg.RegistryPath

Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
  Where-Object { $_.CommandLine -like "*$runner*serve*" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 500

$pipeName = 'Fansivibe.KnowledgeIngestion.v1'
$outFile = Join-Path $env:TEMP ('gg3o3-writer-' + [guid]::NewGuid().ToString('N') + '.out')
$errFile = Join-Path $env:TEMP ('gg3o3-writer-' + [guid]::NewGuid().ToString('N') + '.err')
$probeProcess = $null
try {
  $probeProcess = Start-Process -FilePath $py -ArgumentList @('-I', $runner, 'serve') -WorkingDirectory $cfg.CodeRoot -Credential $WriterCredential -RedirectStandardOutput $outFile -RedirectStandardError $errFile -PassThru -WindowStyle Hidden
  $deadline = (Get-Date).AddSeconds(15)
  $pipe = $null
  while(-not $probeProcess.HasExited -and (Get-Date) -lt $deadline){
    Start-Sleep -Milliseconds 250
    $pipe = Get-ChildItem -Path '\\.\pipe\' -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq $pipeName } | Select-Object -First 1
    if($pipe){ break }
  }
  if($probeProcess.HasExited){
    $err = (Get-Content -LiteralPath $errFile -Raw -ErrorAction SilentlyContinue)
    Fail "writer broker startup probe failed (exit $($probeProcess.ExitCode)): $err"
  }
  Need ($null -ne $pipe) 'writer broker startup probe did not create the broker pipe'
  Write-Host "Writer startup probe succeeded as $($cfg.WriterAccount)."
} finally {
  if($probeProcess -and -not $probeProcess.HasExited){
    Stop-Process -Id $probeProcess.Id -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 500
  }
  Remove-Item -LiteralPath $outFile,$errFile -Force -ErrorAction SilentlyContinue
}

$action = New-ScheduledTaskAction -Execute $py -Argument "-I `"$runner`" serve" -WorkingDirectory $cfg.CodeRoot
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -DisallowHardTerminate:$false -MultipleInstances IgnoreNew
$desc = 'Fansivibe GG3-O2 operational ingestion broker (protected writer principal)'

# Register on demand. Start only after live operator and writer preflight.
Register-ScheduledTask -TaskName $cfg.TaskName -Action $action -Settings $settings -Description $desc -User $WriterCredential.UserName -Password ($WriterCredential.GetNetworkCredential().Password) -RunLevel Limited -Force | Out-Null
Write-Host 'On-demand task registered without a startup trigger.'
