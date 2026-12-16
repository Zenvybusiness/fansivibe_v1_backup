param([Parameter(Mandatory=$true)][string]$ConfigPath,
      [Parameter(Mandatory=$true)][string]$OutDir,
      [Parameter(Mandatory=$true)][string]$Thumbprint,
      [string]$BodyPath)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
Need ($cfg._StewardSid -eq [Security.Principal.WindowsIdentity]::GetCurrent().User.Value) 'run under the approved steward principal'
$now = [DateTimeOffset]::UtcNow
Need ($now -ge [DateTimeOffset]::Parse($cfg.ValidFrom) -and $now -lt [DateTimeOffset]::Parse($cfg.ValidUntil)) 'grant validity window is not active; refusing to sign'
& (Join-Path $PSScriptRoot 'prepare_windows_package.ps1') -ConfigPath $ConfigPath -OutDir $OutDir
$body = Join-Path $OutDir 'unsigned_registry_body.json'
if(-not [string]::IsNullOrWhiteSpace($BodyPath)){ $body = $BodyPath }
$sig = Join-Path $OutDir 'registry.sig.hex'
$packet = Join-Path $OutDir 'registry.packet.json'
$cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
$rsa = [Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
Need ($null -ne $rsa) 'steward certificate must have an accessible RSA key'
try {
  Write-StewardSignature $rsa $cfg.StewardRsaModulusHex $body $sig
} finally { $rsa.Dispose() }
$tool = Join-Path $PSScriptRoot 'gg3_registry_tool.py'
& $cfg.PythonExe $tool make-packet --body $body --signature $sig --out $packet
if($LASTEXITCODE -ne 0){ throw 'registry packet build failed' }
Assert-SignedRegistry $cfg $packet
