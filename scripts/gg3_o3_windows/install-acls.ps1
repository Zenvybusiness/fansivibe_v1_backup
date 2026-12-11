param([Parameter(Mandatory=$true)][string]$ConfigPath)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$rows = Assert-ScopeCsv $cfg.ScopeCsvPath | Out-Null
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
Need $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) 'run install-acls.ps1 as Administrator'

# Must not touch working git repo paths
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
foreach($p in @($cfg.InstallRoot,$cfg.CodeRoot,$cfg.RegistryPath,$cfg.RootPath,$cfg.ConfigPath)){
  $rp = [IO.Path]::GetFullPath($p)
  Need (-not $rp.StartsWith($repo,[System.StringComparison]::OrdinalIgnoreCase)) "refusing to apply ACLs inside git workspace: $rp"
}

New-Item -ItemType Directory -Force -Path $cfg.InstallRoot,$cfg.CodeRoot,(Split-Path -Parent $cfg.RegistryPath),(Split-Path -Parent $cfg.RootPath),(Split-Path -Parent $cfg.ConfigPath) | Out-Null
New-Item -ItemType Directory -Force -Path $cfg.RootPath | Out-Null

$admins = (New-Object Security.Principal.NTAccount('BUILTIN\Administrators')).Translate([Security.Principal.SecurityIdentifier]).Value
$system = 'S-1-5-18'
$steward = $cfg._StewardSid
$writer = $cfg._WriterSid
$operators = @($cfg._OperatorSids)

function Set-DirAcl([string]$Path,[hashtable]$Rules){
  $acl = New-Object System.Security.AccessControl.DirectorySecurity
  $acl.SetAccessRuleProtection($true,$false)
  $acl.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($admins)))
  foreach($sid in $Rules.Keys){
    $rights = [System.Security.AccessControl.FileSystemRights]$Rules[$sid]
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($sid)),$rights,'ContainerInherit,ObjectInherit','None','Allow')
    $acl.AddAccessRule($rule) | Out-Null
  }
  Set-Acl -LiteralPath $Path -AclObject $acl
}
function Set-FileAcl([string]$Path,[hashtable]$Rules){
  $acl = New-Object System.Security.AccessControl.FileSecurity
  $acl.SetAccessRuleProtection($true,$false)
  $acl.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($admins)))
  foreach($sid in $Rules.Keys){
    $rights = [System.Security.AccessControl.FileSystemRights]$Rules[$sid]
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($sid)),$rights,'None','None','Allow')
    $acl.AddAccessRule($rule) | Out-Null
  }
  Set-Acl -LiteralPath $Path -AclObject $acl
}

# Code: Admins/SYSTEM only (no steward/operator/writer modify). Writer needs read/execute.
Set-DirAcl $cfg.CodeRoot @{ $admins='FullControl'; $system='FullControl'; $writer='ReadAndExecute' }
# Registry dir/file: steward owner context represented by write via steward? broker allows steward/admin/system owners for registry; keep registry file steward-writable, no operator/writer write.
Set-DirAcl (Split-Path -Parent $cfg.RegistryPath) @{ $admins='FullControl'; $system='FullControl'; $steward='Modify'; $writer='ReadAndExecute' }
# Root: writer owns/writes; steward/operator no write. Admin/system full for maintenance.
Set-DirAcl $cfg.RootPath @{ $admins='FullControl'; $system='FullControl'; $writer='Modify' }

# Registry file if present
if(Test-Path -LiteralPath $cfg.RegistryPath){
  Set-FileAcl $cfg.RegistryPath @{ $admins='FullControl'; $system='FullControl'; $steward='Modify'; $writer='Read' }
}

# HKLM keys
$base='HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion'
$v1=Join-Path $base 'v1'
$v1c=Join-Path $base 'v1Client'
New-Item -Path $v1 -Force | Out-Null
New-Item -Path $v1c -Force | Out-Null
foreach($k in @($v1,$v1c)){
  $acl = Get-Acl $k
  $acl.SetAccessRuleProtection($true,$false)
  $acl.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($admins)))
  $acl.Access | ForEach-Object { [void]$acl.RemoveAccessRule($_) }
  foreach($sid in @($admins,$system)){
    $rule = New-Object System.Security.AccessControl.RegistryAccessRule((New-Object System.Security.Principal.SecurityIdentifier($sid)), 'FullControl','ContainerInherit,ObjectInherit','None','Allow')
    $acl.AddAccessRule($rule) | Out-Null
  }
  Set-Acl -Path $k -AclObject $acl
}
# v1: writer can read; NO operator
$acl = Get-Acl $v1
$rule = New-Object System.Security.AccessControl.RegistryAccessRule((New-Object System.Security.Principal.SecurityIdentifier($writer)),'ReadKey','ContainerInherit,ObjectInherit','None','Allow')
$acl.AddAccessRule($rule) | Out-Null
Set-Acl -Path $v1 -AclObject $acl
# v1Client: operator read (WriterSid pin only; no secrets)
$acl = Get-Acl $v1c
foreach($op in $operators){
  $rule = New-Object System.Security.AccessControl.RegistryAccessRule((New-Object System.Security.Principal.SecurityIdentifier($op)),'ReadKey','ContainerInherit,ObjectInherit','None','Allow')
  $acl.AddAccessRule($rule) | Out-Null
}
Set-Acl -Path $v1c -AclObject $acl

Write-Host 'ACLs applied for code/registry/root/HKLM v1+v1Client.'
Write-Host 'No bootstrap values written by this script. No task registered. No workspace ACLs changed.'
