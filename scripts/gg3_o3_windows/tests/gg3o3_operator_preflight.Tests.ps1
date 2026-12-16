# Focused operator preflight checks. No installed runner, registry or staging writes.
$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path -Parent $PSScriptRoot) 'gg3o3_common.ps1')

$script:failures = 0
function Assert-True([bool]$Cond,[string]$Msg) {
  if(-not $Cond){ $script:failures++; Write-Host "FAIL: $Msg" } else { Write-Host "PASS: $Msg" }
}
function Assert-Throws([scriptblock]$Block,[string]$Pattern,[string]$Msg) {
  try {
    & $Block
    $script:failures++; Write-Host "FAIL: $Msg (no error)"
  } catch {
    Assert-True ($_.Exception.Message -like $Pattern) $Msg
  }
}

$scriptPath = Join-Path (Split-Path -Parent $PSScriptRoot) 'gg3o3.ps1'
$tokens = $null
$parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($scriptPath, [ref]$tokens, [ref]$parseErrors)
Assert-True ($parseErrors.Count -eq 0) 'operator script parses'
$operatorRun = $ast.Find({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Invoke-OperatorRun' }, $true)
Assert-True ($null -ne $operatorRun) 'operator run function found'
$operatorBody = $operatorRun.Extent.Text
Assert-True ($operatorBody -notmatch '\b(RegistryPath|RootPath|InstallRoot)\b') 'operator run does not read protected registry, staging or install paths'
Assert-True ($operatorBody -match 'Test-OperatorClient') 'operator run preflights the installed client'

$tmp = Join-Path $env:TEMP ('gg3o3-preflight-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
  $missing = Join-Path $tmp 'missing.py'
  $runner = Join-Path $tmp 'runner.py'
  $emitter = Join-Path $tmp 'emitter.py'
  Set-Content -LiteralPath $runner -Value '# fixture' -Encoding ASCII
  Set-Content -LiteralPath $emitter -Value '# fixture' -Encoding ASCII

  Assert-Throws { Test-OperatorClient 'python' $missing $emitter } '*installed runner missing*' 'missing installed runner fails before Python starts'
  Assert-Throws { Test-OperatorClient 'python' $runner $missing } '*installed base emitter missing*' 'missing installed emitter fails before Python starts'

  $ok = Join-Path $tmp 'ok.cmd'
  Set-Content -LiteralPath $ok -Value '@exit /b 0' -Encoding ASCII
  Assert-True ($null -eq (Test-OperatorClient $ok $runner $emitter)) 'successful installed-runner help probe passes'

  $bad = Join-Path $tmp 'bad.cmd'
  Set-Content -LiteralPath $bad -Value '@exit /b 7' -Encoding ASCII
  Assert-Throws { Test-OperatorClient $bad $runner $emitter } '*operator client preflight failed*' 'failed help probe reports a clear preflight error'
} finally {
  Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

if($script:failures){ throw "$($script:failures) operator preflight check(s) failed" }
Write-Host 'ALL OPERATOR PREFLIGHT CHECKS PASSED'
