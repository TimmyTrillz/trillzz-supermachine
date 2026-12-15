[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$StandaloneBinaryDirectory,
    [ValidatePattern('^(?i:[A-Z0-9_.-]*demo[A-Z0-9_.-]*)$')][string]$DemoServer = 'MetaQuotes-Demo'
)

$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $StandaloneBinaryDirectory
if (!$source.PSIsContainer -or $source.LinkType -in @('Junction', 'SymbolicLink') -or
    $source.FullName -match '(?i)(?:\\Program Files(?: \(x86\))?\\|\\MetaQuotes\\Terminal\\|\\APEX\\|\\\.mt5(?:\\|$))') {
    throw 'Supply an existing isolated binary copy. The shared installation is excluded.'
}
$files = @('terminal64.exe','metatester64.exe')
foreach ($file in $files) {
    $item = Get-Item -LiteralPath (Join-Path $source.FullName $file)
    if ($item.PSIsContainer -or $item.LinkType -in @('Junction', 'SymbolicLink')) {
        throw 'Expected unlinked standalone MT5 binaries.'
    }
}
$id = 'TJ-MT5-Independent-Demo-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$profile = (New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) $id)).FullName
$binaries = foreach ($file in $files) {
    $original = Join-Path $source.FullName $file
    $copied = Join-Path $profile $file
    Copy-Item -LiteralPath $original -Destination $copied
    $digest = (Get-FileHash -LiteralPath $original).Hash
    if ((Get-FileHash -LiteralPath $copied).Hash -ne $digest) { throw 'MT5 binary copy failed verification.' }
    [ordered]@{ file = $file; sha256 = $digest; version = (Get-Item -LiteralPath $copied).VersionInfo.FileVersion }
}
[ordered]@{ purpose = 'tj-independent-mt5-demo'; server = $DemoServer; binaries = @($binaries) } |
    ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $profile 'tj-isolated-demo.json') -Encoding utf8
@'
[Experts]
AllowLiveTrading=0
AllowDllImport=0
Enabled=0
Account=0
Profile=0
'@ | Set-Content -LiteralPath (Join-Path $profile 'tj-demo-bootstrap.ini') -Encoding ascii
@'
@echo off
start "" /D "%~dp0" "%~dp0terminal64.exe" /portable /config:"%~dp0tj-demo-bootstrap.ini"
'@ | Set-Content -LiteralPath (Join-Path $profile 'Open-Isolated-Demo.cmd') -Encoding ascii
Write-Output $profile
