$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force

$script:ToolDir    = $PSScriptRoot
$script:PrepRoot   = 'C:\ProgramData\Fansivibe\gg3o3_prep'
$script:PrepTools  = Join-Path $script:PrepRoot 'tools'
$script:PrepInputs = Join-Path $script:PrepRoot 'inputs'
$script:PrepSigning= Join-Path $script:PrepRoot 'signing'
$script:PrepAdmin  = Join-Path $script:PrepRoot 'admin'
$script:ConfigPath = Join-Path $script:PrepSigning 'gg3o3_config.psd1'
$script:RepoConfig = Join-Path $PSScriptRoot 'gg3o3_config.psd1'

$script:RepoRoot = $null
try {
  $cand = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..') -ErrorAction Stop).Path
  if(Test-Path -LiteralPath (Join-Path $cand 'backend') -PathType Container){ $script:RepoRoot = $cand }
} catch { }

$script:PinnedTools = @(
  'GG3O3.Package.psm1'
  'gg3_registry_tool.py'
  'prepare_windows_package.ps1'
  'steward_signing_procedure.ps1'
  'gg3o3_common.ps1'
  'gg3o3.ps1'
  'install-writer-task.ps1'
  'verify-install.ps1'
)
$script:BroadSids = @('S-1-1-0','S-1-5-32-545','S-1-5-11')

function Assert-Elevated {
  $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  Need ($p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'run this action from an elevated Administrator terminal'
}
function Assert-NotElevated {
  $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  Need (-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'run this action from a non-elevated operator terminal'
}
function Test-OperatorClient([string]$PythonExe,[string]$Runner,[string]$Emitter) {
  Need (Test-Path -LiteralPath $Runner -PathType Leaf) 'installed runner missing'
  Need (Test-Path -LiteralPath $Emitter -PathType Leaf) 'installed base emitter missing'
  $probe = & $PythonExe -I $Runner --help 2>&1
  if($LASTEXITCODE -ne 0){ Fail ("operator client preflight failed: " + (($probe | Out-String).Trim())) }
}

function Sync-PrepTools {
  $src = $script:ToolDir
  Need ($null -ne $script:RepoRoot) 'copy tools from the repository scripts/gg3_o3_windows directory'
  foreach($n in $script:PinnedTools){
    $from = Join-Path $src $n
    Need (Test-Path -LiteralPath $from -PathType Leaf) "trusted tool missing: $n"
    Copy-Item -LiteralPath $from -Destination (Join-Path $script:PrepTools $n) -Force
  }
}

function Sync-PrepInputs([hashtable]$Cfg,[string]$SourceDir){
  Need (Test-Path -LiteralPath $SourceDir -PathType Container) "dataset source dir not found: $SourceDir"
  foreach($f in @($Cfg.InputFiles)){
    $leaf = [string]$f
    Need ($Cfg.InputHashes.ContainsKey($leaf)) "no pinned hash for input: $leaf"
    $src = Join-Path $SourceDir $leaf
    Need (Test-Path -LiteralPath $src -PathType Leaf) "input missing in source dir: $leaf"
    $dst = Join-Path $script:PrepInputs $leaf
    Copy-Item -LiteralPath $src -Destination $dst -Force
    $h = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
    Need ($h -eq ([string]$Cfg.InputHashes[$leaf]).ToLowerInvariant()) "input hash mismatch after copy: $leaf"
  }
}

function Assert-InputHash([string]$Path,[hashtable]$Cfg){
  $leaf = Split-Path -Leaf $Path
  Need ($Cfg.ContainsKey('InputHashes') -and $Cfg.InputHashes.ContainsKey($leaf)) "no pinned hash for input: $leaf"
  Need (Test-Path -LiteralPath $Path -PathType Leaf) "input missing: $Path"
  $h = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
  Need ($h -eq ([string]$Cfg.InputHashes[$leaf]).ToLowerInvariant()) "input changed: $leaf"
}

function Ensure-ReceiptKey([string]$Path){
  if(Test-Path -LiteralPath $Path -PathType Leaf){
    $b = [IO.File]::ReadAllBytes($Path)
    Need ($b.Length -ge 32) 'existing receipt key is shorter than 32 bytes; stop'
    return
  }
  $bytes = New-Object byte[] 64
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
  [IO.File]::WriteAllBytes($Path,$bytes)
}

function Convert-RightSid([string]$Value){
  $v = ("$Value").Trim()
  if(-not $v){ return $null }
  if($v.StartsWith('*')){ $v = $v.Substring(1) }
  try { return (Resolve-Sid $v) } catch { return $null }
}

function Get-RightSidSet([string[]]$Values){
  $set = @{}
  foreach($v in $Values){
    $r = Convert-RightSid $v
    if($r){ $set[$r.ToUpperInvariant()] = $true }
  }
  return $set
}

function Get-SeBatchLogonValues([string]$InfPath){
  $vals = @()
  foreach($line in Get-Content -LiteralPath $InfPath){
    if($line -match '^SeBatchLogonRight\s*=\s*(.*)$'){
      $vals = @($matches[1].Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    }
  }
  return ,$vals
}

function Grant-SeBatchLogonRight([string]$Sid){
  $target = Convert-RightSid $Sid
  Need ($target -match '^S-1-') "invalid account or SID: $Sid"
  $key = $target.ToUpperInvariant()
  $tmp = Join-Path $env:TEMP ('gg3o3-secedit-' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Force -Path $tmp | Out-Null
  try {
    $inf = Join-Path $tmp 'rights.inf'
    & secedit /export /cfg $inf /areas USER_RIGHTS | Out-Null
    if($LASTEXITCODE -ne 0){ Fail 'secedit export failed' }
    $lines = Get-Content -LiteralPath $inf
    $existing = Get-SeBatchLogonValues $inf
    if((Get-RightSidSet $existing).ContainsKey($key)){
      Write-Host "SeBatchLogonRight already grants $target"
      return
    }
    $entry = "*$target"
    $hasSection = $false
    $hasLine = $false
    foreach($line in $lines){
      if($line -match '^\s*\[Privilege Rights\]\s*$'){ $hasSection = $true }
      if($line -match '^SeBatchLogonRight\s*='){ $hasLine = $true }
    }
    Need ($hasSection) 'exported policy has no [Privilege Rights] section'
    $vals = @($existing) + $entry
    $out = New-Object System.Collections.Generic.List[string]
    $wrote = $false
    foreach($line in $lines){
      if($line -match '^\s*\[Privilege Rights\]\s*$'){
        $out.Add($line)
        if(-not $hasLine -and -not $wrote){ $out.Add('SeBatchLogonRight = ' + ($vals -join ',')); $wrote = $true }
        continue
      }
      if($line -match '^SeBatchLogonRight\s*='){
        $out.Add('SeBatchLogonRight = ' + ($vals -join ',')); $wrote = $true
        continue
      }
      $out.Add($line)
    }
    Set-Content -LiteralPath $inf -Value $out -Encoding Unicode
    $db = Join-Path $tmp 'local.sdb'
    & secedit /configure /db $db /cfg $inf /areas USER_RIGHTS /quiet | Out-Null
    if($LASTEXITCODE -ne 0){ Fail 'secedit configure failed' }
    $check = Join-Path $tmp 'check.inf'
    & secedit /export /cfg $check /areas USER_RIGHTS | Out-Null
    if($LASTEXITCODE -ne 0){ Fail 'secedit re-export failed' }
    $applied = Get-SeBatchLogonValues $check
    Need ((Get-RightSidSet $applied).ContainsKey($key)) "SeBatchLogonRight was not applied for $target"
  } finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
  }
}

function Compare-ConfigBaseline([string]$PreparedPath,[string]$TrustedPath){
  Need (Test-Path -LiteralPath $TrustedPath -PathType Leaf) 'trusted baseline config missing'
  $prep = Import-PowerShellDataFile -LiteralPath $PreparedPath
  $repo = Import-PowerShellDataFile -LiteralPath $TrustedPath
  # A signed create branch is a separate authorization: its grant identity and
  # inputs are pinned by the steward signature and the allocation manifest, not
  # by the update-grant baseline. Invariants (root, SIDs, paths, base) still match.
  $create = $prep.ContainsKey('CreateKind') -and [bool]$prep.CreateKind
  $branchKeys = @('GrantId','GrantRevision','RegistryRevision','DecisionRef','RevocationRef',
                  'ScopeCsvPath','ScopeCsvSha256','ScopeRowCount','UpdateWorkbookPath','ClaimsCsvPath',
                  'CreateKind','AllocationJsonPath','SignedRegistryPacketPath','ValidFrom','ValidUntil',
                  'InputFiles')
  foreach($k in $repo.Keys){
    if($k -eq 'StewardRsaModulusHex'){ continue }
    if($create -and $k -eq 'InputHashes'){
      foreach($ik in $repo.InputHashes.Keys){
        Need ($prep.InputHashes.ContainsKey($ik) -and ([string]$prep.InputHashes[$ik]) -ceq ([string]$repo.InputHashes[$ik])) "baseline input hash changed: $ik"
      }
      continue
    }
    if($create -and $branchKeys -contains $k){ continue }
    Need ($prep.ContainsKey($k)) "prepared config missing key: $k"
    $a = ($prep[$k] | ConvertTo-Json -Depth 8 -Compress)
    $b = ($repo[$k] | ConvertTo-Json -Depth 8 -Compress)
    Need ($a -ceq $b) "prepared config differs from trusted baseline: $k"
  }
}

function Set-DirAcl([string]$Path,[hashtable]$Rules){
  $admins = 'S-1-5-32-544'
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

function Set-PrepAcls([hashtable]$Cfg){
  $admins = 'S-1-5-32-544'
  $system = 'S-1-5-18'
  $steward = if($Cfg.ContainsKey('_StewardSid')){ $Cfg._StewardSid } else { Resolve-Sid ([string]$Cfg.StewardAccount) }
  $operators = if($Cfg.ContainsKey('_OperatorSids')){ @($Cfg._OperatorSids) } else { @($Cfg.OperatorAccounts | ForEach-Object { Resolve-Sid ([string]$_) }) }
  $base = @{ $admins='FullControl'; $system='FullControl' }
  $tools = $base.Clone(); $tools[$steward]='ReadAndExecute'
  $inputs = $base.Clone(); $inputs[$steward]='ReadAndExecute'
  $signing = $base.Clone(); $signing[$steward]='Modify'
  $adminOnly = $base.Clone()
  foreach($op in $operators){
    $tools[$op]='ReadAndExecute'; $inputs[$op]='ReadAndExecute'; $signing[$op]='ReadAndExecute'
  }
  New-Item -ItemType Directory -Force -Path $script:PrepRoot,$script:PrepTools,$script:PrepInputs,$script:PrepSigning,$script:PrepAdmin | Out-Null
  $prepRoot = @{ $admins='FullControl'; $system='FullControl'; $steward='ReadAndExecute' }
  foreach($op in $operators){ $prepRoot[$op]='ReadAndExecute' }
  Set-DirAcl $script:PrepRoot $prepRoot
  Set-DirAcl $script:PrepTools $tools
  Set-DirAcl $script:PrepInputs $inputs
  Set-DirAcl $script:PrepSigning $signing
  Set-DirAcl $script:PrepAdmin $adminOnly
}

function Get-DirAclSids([string]$Path){
  $map = @{}
  foreach($r in (Get-Acl -LiteralPath $Path).Access){
    if($r.AccessControlType -ne 'Allow'){ continue }
    $sid = try { $r.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value } catch { [string]$r.IdentityReference }
    $map[$sid] = $true
  }
  return $map
}
function Get-RegAclSids([string]$Path){
  $map = @{}
  foreach($r in (Get-Acl -Path $Path).Access){
    if($r.AccessControlType -ne 'Allow'){ continue }
    $sid = try { $r.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value } catch { [string]$r.IdentityReference }
    $map[$sid] = $true
  }
  return $map
}
function Assert-Allow($Map,[string]$Sid,[string]$Label){ Need ($Map.ContainsKey($Sid)) "missing allow ACE for $Sid on $Label" }
function Assert-Deny($Map,[string]$Sid,[string]$Label){ Need (-not $Map.ContainsKey($Sid)) "unexpected allow ACE for $Sid on $Label" }
function Assert-NoBroad($Map,[string]$Label){ foreach($s in $script:BroadSids){ Need (-not $Map.ContainsKey($s)) "broad ACE $s on $Label" } }

function Assert-LiveBoundary([hashtable]$Cfg){
  $writer = $Cfg._WriterSid
  $op = $Cfg._OperatorSids[0]
  $steward = $Cfg._StewardSid
  $broker = Join-Path $Cfg.CodeRoot 'app\data\ffo\windows_ingest_broker.py'
  $registryParent = Split-Path -Parent $Cfg.RegistryPath
  $rootParent = Split-Path -Parent $Cfg.RootPath

  $m = Get-DirAclSids $Cfg.InstallRoot; Assert-Allow $m $writer 'InstallRoot'; Assert-Allow $m $op 'InstallRoot'; Assert-Deny $m $steward 'InstallRoot'; Assert-NoBroad $m 'InstallRoot'
  $m = Get-DirAclSids $Cfg.CodeRoot;    Assert-Allow $m $writer 'CodeRoot';    Assert-Allow $m $op 'CodeRoot';    Assert-Deny $m $steward 'CodeRoot';    Assert-NoBroad $m 'CodeRoot'
  $m = Get-DirAclSids $broker;          Assert-Allow $m $writer 'broker';       Assert-Allow $m $op 'broker';       Assert-Deny $m $steward 'broker'
  $m = Get-DirAclSids $registryParent;  Assert-Allow $m $writer 'registryParent'; Assert-Deny $m $op 'registryParent'
  $m = Get-DirAclSids $rootParent;      Assert-Allow $m $writer 'rootParent';   Assert-Deny $m $op 'rootParent'
  $m = Get-DirAclSids $Cfg.RootPath;    Assert-Allow $m $writer 'RootPath';     Assert-Deny $m $op 'RootPath'
  $m = Get-DirAclSids $Cfg.RegistryPath;Assert-Allow $m $writer 'RegistryPath'; Assert-Deny $m $op 'RegistryPath'

  $v1 = Get-RegAclSids 'HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1'
  Assert-Allow $v1 $writer 'HKLM v1'; Assert-Deny $v1 $op 'HKLM v1'; Assert-NoBroad $v1 'HKLM v1'
  $v1c = Get-RegAclSids 'HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1Client'
  Assert-Allow $v1c $op 'HKLM v1Client'; Assert-Deny $v1c $writer 'HKLM v1Client'; Assert-NoBroad $v1c 'HKLM v1Client'
}

function Get-AdminConfig {
  $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

