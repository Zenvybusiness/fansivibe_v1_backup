param([Parameter(Mandatory=$true)][string]$ConfigPath,[Parameter(Mandatory=$true)][string]$ReceiptKeyFile)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'GG3O3.Package.psm1') -Force
$cfg = Read-Config $ConfigPath
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
Need ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'run install-bootstrap.ps1 as Administrator'
Need (Test-Path -LiteralPath $ReceiptKeyFile) "receipt key file not found: $ReceiptKeyFile"
Assert-SignedRegistry $cfg $cfg.RegistryPath
$bytes = [IO.File]::ReadAllBytes($ReceiptKeyFile)
Need ($bytes.Length -ge 32) 'receipt key must be at least 32 bytes'
$v1='HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1'
$v1c='HKLM:\SOFTWARE\Fansivibe\KnowledgeIngestion\v1Client'
Need (Test-Path $v1) 'missing HKLM v1 (run install-acls.ps1 first)'
Need (Test-Path $v1c) 'missing HKLM v1Client (run install-acls.ps1 first)'
$configJson = Build-ConfigJson $cfg
# sanity parse
$j = $configJson | ConvertFrom-Json
Need ($j.format -eq 'gg3-o2-installed-windows/1') 'unexpected config format'
New-ItemProperty -Path $v1 -Name Configuration -PropertyType String -Value $configJson -Force | Out-Null
New-ItemProperty -Path $v1 -Name ReceiptKey -PropertyType Binary -Value $bytes -Force | Out-Null
New-ItemProperty -Path $v1c -Name WriterSid -PropertyType String -Value $cfg._WriterSid -Force | Out-Null
Write-Host 'HKLM bootstrap values written (Configuration REG_SZ, ReceiptKey REG_BINARY, v1Client WriterSid REG_SZ).'
Write-Host 'Receipt key bytes were not printed. Protect/delete the source file per policy.'
