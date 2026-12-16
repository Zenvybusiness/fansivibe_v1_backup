param([Parameter(Mandatory=$true)][string]$ConfigPath)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$rows = Assert-ScopeCsv -Path $cfg.ScopeCsvPath -Config $cfg | Out-Null
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
Need ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'run install-acls.ps1 as Administrator'

# Must not touch working git repo paths
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
foreach($p in @($cfg.InstallRoot,$cfg.CodeRoot,$cfg.RegistryPath,$cfg.RootPath,$cfg.ConfigPath)){
  $rp = [IO.Path]::GetFullPath($p)
  Need (-not $rp.StartsWith($repo,[System.StringComparison]::OrdinalIgnoreCase)) "refusing to apply ACLs inside git workspace: $rp"
}

$broker = Join-Path $cfg.CodeRoot 'app\data\ffo\windows_ingest_broker.py'
Need (Test-Path -LiteralPath $broker -PathType Leaf) 'copy protected backend before installing ACLs'
Need (Test-Path -LiteralPath $cfg.RegistryPath -PathType Leaf) 'copy verified signed packet before installing ACLs'
Assert-SignedRegistry $cfg $cfg.RegistryPath
$install = [IO.Path]::GetFullPath($cfg.InstallRoot).TrimEnd('\') + '\'
foreach($p in @($cfg.CodeRoot,$cfg.RegistryPath,$cfg.RootPath,$cfg.ConfigPath)){
  Need ([IO.Path]::GetFullPath($p).StartsWith($install,[StringComparison]::OrdinalIgnoreCase)) "path must be under InstallRoot: $p"
}
$paths = @($cfg.CodeRoot,(Split-Path -Parent $cfg.RegistryPath),(Split-Path -Parent $cfg.RootPath),$cfg.RootPath)
Need (@($paths | Select-Object -Unique).Count -eq $paths.Count) 'code, registry parent, staging parent and root must differ'
foreach($p in @($paths) + @($cfg.InstallRoot,$cfg.RegistryPath,$broker)){
  while($p){
    if(Test-Path -LiteralPath $p){
      Need (-not ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) "reparse point: $p"
    }
    $parent = Split-Path -Parent $p
    if($parent -eq $p){ break }
    $p = $parent
  }
}
New-Item -ItemType Directory -Force -Path $cfg.InstallRoot,$cfg.CodeRoot,(Split-Path -Parent $cfg.RegistryPath),(Split-Path -Parent $cfg.RootPath),(Split-Path -Parent $cfg.ConfigPath) | Out-Null
New-Item -ItemType Directory -Force -Path $cfg.RootPath | Out-Null

$admins = 'S-1-5-32-544'
$system = 'S-1-5-18'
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

# Protect every broker-checked leaf and prevent path replacement at its parents.
$rules = Get-ProtectedPathRules $writer $operators
Set-DirAcl $cfg.InstallRoot $rules.Code
Set-DirAcl $cfg.CodeRoot $rules.Code
Set-DirAcl (Split-Path -Parent $cfg.RegistryPath) $rules.Parent
Set-DirAcl (Split-Path -Parent $cfg.RootPath) $rules.Parent
Set-DirAcl $cfg.RootPath $rules.Root
Set-FileAcl $broker $rules.Code
Set-FileAcl $cfg.RegistryPath $rules.Registry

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
