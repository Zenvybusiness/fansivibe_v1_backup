$ErrorActionPreference='Stop'
function Fail($m){ throw "GG3-O3: $m" }
function Need($cond,$m){ if(-not $cond){ Fail $m } }
function Is-Placeholder($v){ return [string]::IsNullOrWhiteSpace([string]$v) -or [string]$v -match '^<.+>$' }
function Resolve-Sid([string]$AccountOrSid){
  if($AccountOrSid -match '^S-1-'){ return $AccountOrSid }
  $nt = New-Object System.Security.Principal.NTAccount($AccountOrSid)
  return ($nt.Translate([System.Security.Principal.SecurityIdentifier])).Value
}
function Read-Config([string]$Path){
  Need (Test-Path -LiteralPath $Path) "config not found: $Path"
  $cfg = Import-PowerShellDataFile -LiteralPath $Path
  foreach($k in 'RegistryId','RegistryRevision','DecisionRef','GrantId','GrantRevision','ValidFrom','ValidUntil','RevocationRef','BaseDigest','StewardAccount','WriterAccount','OperatorAccounts','InstallRoot','CodeRoot','RegistryPath','RootPath','ConfigPath','StewardRsaModulusHex','ScopeCsvPath','SignedRegistryPacketPath','PythonExe','TaskName'){
    Need ($cfg.ContainsKey($k)) "missing config key: $k"
  }
  foreach($k in 'RegistryId','DecisionRef','GrantId','ValidFrom','ValidUntil','RevocationRef','BaseDigest','StewardAccount','WriterAccount','InstallRoot','CodeRoot','RegistryPath','RootPath','ConfigPath','StewardRsaModulusHex','ScopeCsvPath','PythonExe','TaskName'){
    if(Is-Placeholder $cfg[$k]){ Fail "placeholder remains: $k" }
  }
  # SignedRegistryPacketPath may be placeholder during prepare/signing-prep; verify/install require it.
  Need (-not (Is-Placeholder ($cfg.OperatorAccounts -join ';'))) "placeholder remains: OperatorAccounts"
  Need ([int]$cfg.RegistryRevision -ge 1) "RegistryRevision must be >=1"
  Need ([int]$cfg.GrantRevision -ge 1) "GrantRevision must be >=1"
  foreach($p in @($cfg.InstallRoot,$cfg.CodeRoot,$cfg.RegistryPath,$cfg.RootPath,$cfg.ConfigPath,$cfg.ScopeCsvPath)){
    Need ([System.IO.Path]::IsPathRooted($p)) "path must be absolute: $p"
  }
  Need ($cfg.RegistryPath.ToLower().EndsWith('.registry.json')) 'RegistryPath must end with .registry.json'
  Need ($cfg.BaseDigest -match '^[0-9a-f]{64}$') 'BaseDigest must be lowercase sha256 hex'
  Need ($cfg.StewardRsaModulusHex -match '^[0-9a-f]+$') 'StewardRsaModulusHex must be lowercase hex (no 0x)'
  Need (($cfg.PythonExe -match '^[A-Za-z]:[\\/]') -and (Test-Path -LiteralPath $cfg.PythonExe -PathType Leaf)) 'use an absolute installed Python executable'
  Need ($cfg.BaseDigest -eq 'e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30') 'config base differs from the approved KE6 update input'
  if($cfg.ContainsKey('CreateKind') -and [bool]$cfg.CreateKind){
    foreach($k in 'AllocationJsonPath','ScopeRowCount','ScopeCsvSha256'){ Need ($cfg.ContainsKey($k)) "create mode requires: $k" }
    Need (Test-Path -LiteralPath $cfg.AllocationJsonPath -PathType Leaf) 'AllocationJsonPath not found'
    Need ([int]$cfg.ScopeRowCount -gt 0) 'ScopeRowCount must be positive'
  }
  foreach($key in 'ValidFrom','ValidUntil'){
    Need ([string]$cfg[$key] -match '(Z|[+-]\d{2}:\d{2})$') "UTC offset is required: $key"
  }
  Need ([DateTimeOffset]::Parse($cfg.ValidFrom) -lt [DateTimeOffset]::Parse($cfg.ValidUntil)) 'invalid grant validity interval'
  $cfg._StewardSid = Resolve-Sid ([string]$cfg.StewardAccount)
  $cfg._WriterSid = Resolve-Sid ([string]$cfg.WriterAccount)
  $cfg._OperatorSids = @($cfg.OperatorAccounts | ForEach-Object { Resolve-Sid ([string]$_) })
  Need ($cfg._StewardSid -ne $cfg._WriterSid) 'steward and writer SIDs must differ'
  Need ($cfg._OperatorSids.Count -eq 1) 'one explicitly approved operator SID is required'
  Need ($cfg._StewardSid -ne $cfg._OperatorSids[0]) 'steward and operator principals must differ'
  Need (-not ($cfg._OperatorSids -contains $cfg._WriterSid)) 'writer must not be operator'
  return $cfg
}
function Assert-ScopeCsv([string]$Path,[hashtable]$Config,[string]$ExpectedHash,[int]$ExpectedCount=0,[switch]$SkipShape){
  $create = [bool]($Config -and $Config.ContainsKey('CreateKind') -and $Config.CreateKind)
  if($Config){
    if($Config.ContainsKey('ScopeCsvSha256') -and -not [string]::IsNullOrWhiteSpace([string]$Config.ScopeCsvSha256)){ $ExpectedHash = [string]$Config.ScopeCsvSha256 }
    if($Config.ContainsKey('ScopeRowCount') -and [int]$Config.ScopeRowCount -gt 0){ $ExpectedCount = [int]$Config.ScopeRowCount }
  }
  if([string]::IsNullOrWhiteSpace($ExpectedHash)){
    if($create){ Fail 'ScopeCsvSha256 is required for create mode' }
    $ExpectedHash = 'a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6'
  }
  if($ExpectedCount -le 0){ $ExpectedCount = 21 }
  $actualHash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
  Need ($actualHash -eq $ExpectedHash.ToLowerInvariant()) "scope must be the exact approved $ExpectedCount-record proposal bytes"
  $rows = Import-Csv -LiteralPath $Path
  Need ($rows.Count -eq $ExpectedCount) "scope row count must be $ExpectedCount, got $($rows.Count)"
  $ids = @($rows | ForEach-Object { $_.doc_id })
  Need ((@($ids | Select-Object -Unique)).Count -eq $ExpectedCount) 'scope doc_id values must be unique'
  if(-not $SkipShape){
    foreach($r in $rows){
      foreach($k in 'domain','sheet','record_class','operation','doc_type','entity_kind','doc_id'){ Need (-not [string]::IsNullOrWhiteSpace($r.$k)) "scope missing $k" }
      if($create){
        $term = ($r.domain -eq 'KE6' -and $r.sheet -eq '02_Hairstyles' -and $r.record_class -eq 'term' -and $r.operation -eq 'create' -and $r.doc_type -eq 'term' -and $r.entity_kind -eq 'hair' -and $r.doc_id -like 'term-hair-*')
        $rule = ($r.domain -eq 'KE6' -and $r.sheet -eq '13_Rules' -and $r.record_class -eq 'rule' -and $r.operation -eq 'create' -and $r.doc_type -eq 'rule' -and $r.entity_kind -eq 'hair' -and $r.doc_id -like 'rule-hairstyle-*')
        Need ($term -or $rule) "scope row outside approved KE6 create shape: $($r.doc_id)"
      } else {
        Need ($r.domain -eq 'KE6' -and $r.sheet -eq '02_Hairstyles' -and $r.record_class -eq 'term' -and $r.operation -eq 'update' -and $r.doc_type -eq 'term' -and $r.entity_kind -eq 'hair') "scope row outside approved KE6 update shape: $($r.doc_id)"
      }
    }
  }
  return $rows
}
function Build-ConfigJson($cfg){
  $obj = [ordered]@{
    format='gg3-o2-installed-windows/1'
    registry=$cfg.RegistryPath
    root=$cfg.RootPath
    registry_id=$cfg.RegistryId
    revision=[int]$cfg.RegistryRevision
    steward_sid=$cfg._StewardSid
    writer_sid=$cfg._WriterSid
    operators=@($cfg._OperatorSids)
    rsa_modulus_hex=$cfg.StewardRsaModulusHex.ToLower()
  }
  return ($obj | ConvertTo-Json -Depth 6 -Compress)
}
function Get-RegistryBodyObject($cfg,$scopeRows,$allocations=@()){
  $scopes = @($scopeRows | ForEach-Object { [ordered]@{domain=$_.domain;sheet=$_.sheet;record_class=$_.record_class;operation=$_.operation;doc_type=$_.doc_type;entity_kind=$_.entity_kind;doc_id=$_.doc_id} })
  $grant = [ordered]@{
    allocations=@($allocations); authority=$cfg._StewardSid; base_digest=$cfg.BaseDigest; decision_ref=$cfg.DecisionRef; exclusions=@('review','publish','eligibility','release','schema-expansion');
    format='gg3-o2-update-grant/1'; grant_id=$cfg.GrantId; grant_revision=[int]$cfg.GrantRevision; operator=$cfg._OperatorSids[0]; registry_id=$cfg.RegistryId; registry_revision=[int]$cfg.RegistryRevision;
    revocation_ref=$cfg.RevocationRef; revoked=$false; root=$cfg.RootPath; scopes=$scopes; valid_from=$cfg.ValidFrom; valid_until=$cfg.ValidUntil
  }
  return [ordered]@{format='gg3-o2-operational-registry/1'; grants=@($grant); id=$cfg.RegistryId; revision=[int]$cfg.RegistryRevision; root=$cfg.RootPath; selection=@(); steward=$cfg._StewardSid; supersession=@()}
}
function Get-AllocationObjects($cfg,$scopeRows){
  Need ($cfg.ContainsKey('AllocationJsonPath') -and -not (Is-Placeholder $cfg.AllocationJsonPath)) 'create requires AllocationJsonPath'
  $manifest = Get-Content -LiteralPath $cfg.AllocationJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $byId = @{}
  foreach($s in $scopeRows){ $byId[$s.doc_id] = $s }
  $out = @()
  $seen = @{}
  foreach($a in @($manifest)){
    $docId = [string]$a.doc_id
    Need ($byId.ContainsKey($docId)) "allocation doc_id not in scope: $docId"
    Need (-not $seen.ContainsKey($docId)) "duplicate allocation: $docId"
    $seen[$docId] = $true
    $s = $byId[$docId]
    if($s.doc_type -eq 'term'){
      Need (-not [string]::IsNullOrWhiteSpace([string]$a.canonical_id) -and -not [string]::IsNullOrWhiteSpace([string]$a.family) -and -not [string]::IsNullOrWhiteSpace([string]$a.hair_profile_json)) "term allocation missing hairstyle fields: $docId"
    } elseif($s.doc_type -eq 'rule'){
      Need ([string]::IsNullOrWhiteSpace([string]$a.canonical_id) -and $null -eq $a.parent -and [string]::IsNullOrWhiteSpace([string]$a.family) -and [string]::IsNullOrWhiteSpace([string]$a.hair_profile_json)) "rule allocation carries hairstyle fields: $docId"
    } else {
      Fail "unsupported create doc_type: $docId"
    }
    $out += [ordered]@{
      scope=[ordered]@{domain=$s.domain;sheet=$s.sheet;record_class=$s.record_class;operation=$s.operation;doc_type=$s.doc_type;entity_kind=$s.entity_kind;doc_id=$s.doc_id}
      proposed_label=$a.proposed_label; canonical_id=$a.canonical_id; name=$a.name; aliases=@($a.aliases); status=$a.status; parent=$a.parent; family=$a.family; hair_profile_json=$a.hair_profile_json
    }
  }
  Need ($seen.Count -eq $byId.Count) 'allocation manifest must cover every create scope'
  return $out
}
function Assert-SignedRegistry($cfg,[string]$PacketPath) {
  $tool = Join-Path $PSScriptRoot 'gg3_registry_tool.py'
  $create = [bool]($cfg.ContainsKey('CreateKind') -and $cfg.CreateKind)
  $rows = Assert-ScopeCsv -Path $cfg.ScopeCsvPath -Config $cfg
  $allocations = @()
  if($create){ $allocations = @(Get-AllocationObjects $cfg $rows) }
  $kind = if($create){ 'create' } else { 'update' }
  & $cfg.PythonExe $tool verify --packet $PacketPath --modulus-hex $cfg.StewardRsaModulusHex --expect-root $cfg.RootPath --expect-registry-id $cfg.RegistryId --expect-revision $cfg.RegistryRevision --expect-grant-id $cfg.GrantId --expect-base-digest $cfg.BaseDigest --expect-scope-count $rows.Count --kind $kind --expect-scope-csv $cfg.ScopeCsvPath
  if($LASTEXITCODE -ne 0){ Fail 'installed packet signature or exact scope verification failed' }
  $json = Get-Content -LiteralPath $PacketPath -Raw -Encoding UTF8
  $params = @{ InputObject=$json }
  if((Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')){ $params.DateKind='String' }
  $body = (ConvertFrom-Json @params).body
  $expected = Get-RegistryBodyObject $cfg $rows $allocations
  $matches = @(@($body.grants) | Where-Object { $_.grant_id -eq $cfg.GrantId })
  Need ($matches.Count -eq 1) "expected exactly one signed grant for $($cfg.GrantId)"
  $selection = @($body.selection)
  if($cfg.ContainsKey('SelectionPinsPath') -and -not (Is-Placeholder ([string]$cfg.SelectionPinsPath))){
    $pins = @((Get-Content -LiteralPath $cfg.SelectionPinsPath -Raw -Encoding UTF8 | ConvertFrom-Json) | ForEach-Object { $_ })
    Need ($selection.Count -eq $pins.Count) 'selection pin count mismatch'
    for($i = 0; $i -lt $pins.Count; $i++){
      foreach($f in 'batch','doc_id','canonical_id','version','digest'){
        Need (([string]$selection[$i].$f) -ceq ([string]$pins[$i].$f)) "selection pin $i $f mismatch"
      }
    }
  } else {
    Need ($selection.Count -eq 0) 'unexpected selected draft'
  }
  Need (@($body.supersession).Count -eq 0) 'unexpected supersession'
  $actual = $matches[0]
  foreach($key in 'allocations','authority','decision_ref','exclusions','format','grant_revision','operator','registry_id','registry_revision','revocation_ref','revoked','root','valid_from','valid_until'){
    if($key -eq 'allocations'){
      $xa = @($actual.allocations); $ya = @($expected.grants[0].allocations)
      Need ($xa.Count -eq $ya.Count) 'signed grant disagrees with config: allocation count'
      for($i = 0; $i -lt $xa.Count; $i++){
        foreach($f in 'canonical_id','name','proposed_label','status','parent','family','hair_profile_json'){
          Need (([string]$xa[$i].$f) -ceq ([string]$ya[$i].$f)) "signed grant disagrees with config: allocation $i $f"
        }
        Need ((@($xa[$i].aliases) | ConvertTo-Json -Compress) -ceq (@($ya[$i].aliases) | ConvertTo-Json -Compress)) "signed grant disagrees with config: allocation $i aliases"
        foreach($f in 'domain','sheet','record_class','operation','doc_type','entity_kind','doc_id'){
          Need ($xa[$i].scope.$f -ceq $ya[$i].scope.$f) "signed grant disagrees with config: allocation $i scope.$f"
        }
      }
      continue
    }
    Need (($actual.$key | ConvertTo-Json -Compress -Depth 5) -ceq ($expected.grants[0][$key] | ConvertTo-Json -Compress -Depth 5)) "signed grant disagrees with config: $key"
  }
  Need ($body.format -ceq $expected.format -and $body.steward -ceq $expected.steward) 'signed registry format or steward mismatch'
}
function Write-StewardSignature($rsa,[string]$ExpectedModulus,[string]$BodyPath,[string]$SignaturePath){
  $public = $rsa.ExportParameters($false)
  $modulus = ([BitConverter]::ToString($public.Modulus) -replace '-','').ToLowerInvariant()
  Need ($modulus -ceq $ExpectedModulus) 'certificate modulus differs from the steward pin'
  Need (([BitConverter]::ToString($public.Exponent)) -eq '01-00-01') 'RSA public exponent must be 65537'
  $message = [byte[]]([Text.Encoding]::ASCII.GetBytes("Fansivibe GG3-O2 registry" + [char]0) + [IO.File]::ReadAllBytes($BodyPath))
  $signature = $rsa.SignData($message,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
  [IO.File]::WriteAllText($SignaturePath, '0x' + (([BitConverter]::ToString($signature) -replace '-','').ToLowerInvariant()))
}

function Get-ProtectedPathRules([string]$Writer,[string[]]$Operators){
  $admins='S-1-5-32-544'
  $system='S-1-5-18'
  $read = @{ $admins='FullControl'; $system='FullControl'; $Writer='ReadAndExecute' }
  foreach($op in $Operators){ $read[$op]='ReadAndExecute' }
  @{
    Code=$read
    Parent=@{ $admins='FullControl'; $system='FullControl'; $Writer='ReadAndExecute' }
    Root=@{ $admins='FullControl'; $system='FullControl'; $Writer='Modify' }
    Registry=@{ $admins='FullControl'; $system='FullControl'; $Writer='Read' }
  }
}
Export-ModuleMember -Function Read-Config,Assert-ScopeCsv,Build-ConfigJson,Get-RegistryBodyObject,Get-AllocationObjects,Resolve-Sid,Write-StewardSignature,Get-ProtectedPathRules,Assert-SignedRegistry,Is-Placeholder,Fail,Need
