param([Parameter(Mandatory=$true)][string]$ConfigPath,[switch]$CreateLocalWriterUser)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
Need $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) 'run install-writer-task.ps1 as Administrator'

$runner = Join-Path $cfg.CodeRoot 'scripts\knowledge_ingest_operational.py'
Need (Test-Path -LiteralPath $runner) "installed runner missing: $runner (copy protected code to CodeRoot first)"
$py = $cfg.PythonExe

if($CreateLocalWriterUser){
  $name = ($cfg.WriterAccount -split '\\')[-1]
  if(-not (Get-LocalUser -Name $name -ErrorAction SilentlyContinue)){
    $pw = Read-Host -AsSecureString "Enter NEW password for local writer account '$name' (input hidden)"
    New-LocalUser -Name $name -Password $pw -PasswordNeverExpires:$true -UserMayNotChangePassword:$true -AccountNeverExpires:$true | Out-Null
    Write-Host "Created local user $name (no password shown)."
  }
}

$action = New-ScheduledTaskAction -Execute $py -Argument "`"$runner`" serve" -WorkingDirectory $cfg.CodeRoot
$trigger = New-ScheduledTaskTrigger -AtStartup
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DisallowHardTerminate:$false -MultipleInstances IgnoreNew
$desc = 'Fansivibe GG3-O2 operational ingestion broker (protected writer principal)'

# Do not print secrets. RegisterTaskDefinition will prompt for credentials when needed for password-based account.
$taskUser = $cfg.WriterAccount
Write-Host "Registering scheduled task '$($cfg.TaskName)' to run as $taskUser"
Register-ScheduledTask -TaskName $cfg.TaskName -Action $action -Trigger $trigger -Settings $settings -Description $desc -User $taskUser -RunLevel LeastPrivilege -Force | Out-Null
Write-Host "Task registered. Verify: Get-ScheduledTask -TaskName '$($cfg.TaskName)' | Format-List *"
Write-Host 'Do not start task until install-acls and verify-install pass and HKLM bootstrap values are set.'
