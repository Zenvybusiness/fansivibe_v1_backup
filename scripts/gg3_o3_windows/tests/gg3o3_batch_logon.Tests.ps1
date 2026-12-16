# Focused checks for SeBatchLogonRight SID normalization. No policy is written.
$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path -Parent $PSScriptRoot) 'gg3o3_common.ps1')

$script:failures = 0
function Assert-True([bool]$Cond, [string]$Msg) {
  if (-not $Cond) { $script:failures++; Write-Host "FAIL: $Msg" } else { Write-Host "PASS: $Msg" }
}

$raw = 'S-1-5-32-544'
Assert-True ((Convert-RightSid $raw) -eq $raw) 'raw SID is unchanged'
Assert-True ((Convert-RightSid "*$raw") -eq $raw) 'leading-asterisk SID is normalized'
Assert-True ($null -eq (Convert-RightSid '   ')) 'blank entry is ignored'
Assert-True ($null -eq (Convert-RightSid 'not-a-real-account-xyz')) 'unresolvable entry is ignored, not fatal'

$me = [Security.Principal.WindowsIdentity]::GetCurrent()
$meSid = $me.User.Value
Assert-True ((Convert-RightSid $me.Name) -eq $meSid) "computer-qualified name resolves ($($me.Name))"

$bare = $me.Name.Split('\')[-1]
$bareSid = Convert-RightSid $bare
if ($bareSid) { Assert-True ($bareSid -eq $meSid) "bare account name resolves ($bare)" }
else { Write-Host "SKIP: bare name not locally resolvable ($bare)" }

$writerSid = Convert-RightSid 'fansivibe_writer'
if ($writerSid) {
  Assert-True ((Convert-RightSid "$env:COMPUTERNAME\fansivibe_writer") -eq $writerSid) 'computer-qualified writer name resolves'
  $observed = 'fansivibe_writer,*S-1-5-32-544,*S-1-5-32-551,*S-1-5-32-559'
  $set = Get-RightSidSet $observed.Split(',')
  Assert-True ($set.ContainsKey($writerSid.ToUpperInvariant())) 'observed account-name export satisfies the writer SID'
}
else { Write-Host 'SKIP: fansivibe_writer not present on this host' }

$builtins = Get-RightSidSet @('*S-1-5-32-544', '*S-1-5-32-551', '*S-1-5-32-559')
Assert-True ($builtins.ContainsKey('S-1-5-32-544') -and $builtins.ContainsKey('S-1-5-32-551') -and $builtins.ContainsKey('S-1-5-32-559')) 'existing built-in rights are preserved'

if ($script:failures) { throw "$($script:failures) batch-logon normalization check(s) failed" }
Write-Host 'ALL BATCH-LOGON NORMALIZATION CHECKS PASSED'
