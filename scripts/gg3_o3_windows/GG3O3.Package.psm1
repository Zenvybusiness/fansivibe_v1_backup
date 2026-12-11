param([Parameter(Mandatory=$true)][string]$ConfigPath)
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
  $cfg._StewardSid = Resolve-Sid ([string]$cfg.StewardAccount)
  $cfg._WriterSid = Resolve-Sid ([string]$cfg.WriterAccount)
  $cfg._OperatorSids = @($cfg.OperatorAccounts | ForEach-Object { Resolve-Sid ([string]$_) })
  Need ($cfg._StewardSid -ne $cfg._WriterSid) 'steward and writer SIDs must differ'
  Need ($cfg._OperatorSids.Count -ge 1) 'at least one operator SID required'
  Need (-not ($cfg._OperatorSids -contains $cfg._WriterSid)) 'writer must not be operator'
  return $cfg
}
function Assert-ScopeCsv([string]$Path){
  $rows = Import-Csv -LiteralPath $Path
  Need ($rows.Count -eq 22) "scope row count must be 22, got $($rows.Count)"
  $ids = @($rows | ForEach-Object { $_.doc_id })
  Need ((@($ids | Select-Object -Unique)).Count -eq 22) 'scope doc_id values must be unique'
  foreach($r in $rows){
    foreach($k in 'domain','sheet','record_class','operation','doc_type','entity_kind','doc_id'){ Need (-not [string]::IsNullOrWhiteSpace($r.$k)) "scope missing $k" }
    Need ($r.domain -eq 'KE6' -and $r.sheet -eq '02_Hairstyles' -and $r.record_class -eq 'term' -and $r.operation -eq 'update' -and $r.doc_type -eq 'term' -and $r.entity_kind -eq 'hair') "scope row outside approved KE6 R01 shape: $($r.doc_id)"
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
function Get-RegistryBodyObject($cfg,$scopeRows){
  $scopes = @($scopeRows | ForEach-Object { [ordered]@{domain=$_.domain;sheet=$_.sheet;record_class=$_.record_class;operation=$_.operation;doc_type=$_.doc_type;entity_kind=$_.entity_kind;doc_id=$_.doc_id} })
  $grant = [ordered]@{
    allocations=@(); authority=$cfg._StewardSid; base_digest=$cfg.BaseDigest; decision_ref=$cfg.DecisionRef; exclusions=@('review','publish','eligibility','release','schema-expansion');
    format='gg3-o2-update-grant/1'; grant_id=$cfg.GrantId; grant_revision=[int]$cfg.GrantRevision; operator=$cfg._OperatorSids[0]; registry_id=$cfg.RegistryId; registry_revision=[int]$cfg.RegistryRevision;
    revocation_ref=$cfg.RevocationRef; revoked=$false; root=$cfg.RootPath; scopes=$scopes; valid_from=$cfg.ValidFrom; valid_until=$cfg.ValidUntil
  }
  return [ordered]@{format='gg3-o2-operational-registry/1'; grants=@($grant); id=$cfg.RegistryId; revision=[int]$cfg.RegistryRevision; root=$cfg.RootPath; selection=@(); steward=$cfg._StewardSid; supersession=@()}
}
Export-ModuleMember -Function Read-Config,Assert-ScopeCsv,Build-ConfigJson,Get-RegistryBodyObject,Resolve-Sid,Is-Placeholder,Fail,Need
