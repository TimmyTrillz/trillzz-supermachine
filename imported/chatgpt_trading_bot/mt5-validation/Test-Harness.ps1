[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$BuildManifest,
    [string]$Installation = 'C:\Program Files\MetaTrader 5',
    [switch]$RealTickSmoke
)

$ErrorActionPreference = 'Stop'
$manifestPath = (Get-Item -LiteralPath $BuildManifest).FullName
$build = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$artifact = Join-Path (Split-Path -Parent $manifestPath) 'TjRiskGateHarness.ex5'
$expected = @($build.sha256 | Where-Object file -eq 'TjRiskGateHarness.ex5')
if (!$build.success -or $expected.Count -ne 1 -or (Get-FileHash -LiteralPath $artifact).Hash -ne $expected[0].hash) {
    throw 'The harness binary does not match a successful build manifest.'
}

$evidenceType = if ($RealTickSmoke) { 'real_tick_smoke' } else { 'synthetic_mql5' }
$model = if ($RealTickSmoke) { 4 } else { 3 }
$runName = $evidenceType + '-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$portable = Join-Path ([IO.Path]::GetTempPath()) "tj-mt5-$runName"
$evidence = Join-Path $PSScriptRoot "evidence/$runName"
New-Item -ItemType Directory -Path $portable,$evidence | Out-Null
$experts = New-Item -ItemType Directory -Path (Join-Path $portable 'MQL5/Experts/TjValidation')
$files = @('terminal64.exe', 'metatester64.exe')
foreach ($file in $files) {
    Copy-Item -LiteralPath (Join-Path $Installation $file) -Destination $portable
}
Copy-Item -LiteralPath $artifact -Destination $experts.FullName
$ini = Join-Path $evidence 'tester.ini'
@"
[Experts]
Enabled=0
AllowLiveTrading=0
AllowDllImport=0

[Tester]
Expert=TjValidation\TjRiskGateHarness.ex5
Symbol=EURUSD
Period=M1
Model=$model
FromDate=2026.11.02
ToDate=2026.11.03
Optimization=0
ForwardMode=0
Deposit=5000
Currency=USD
Leverage=1:100
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report=harness.htm
ReplaceReport=0
ShutdownTerminal=1
"@ | Set-Content -LiteralPath $ini -Encoding ascii

$terminal = Join-Path $portable 'terminal64.exe'
$start = Get-Date
$child = Start-Process -FilePath $terminal -ArgumentList @('/portable', ('/config:"' + $ini + '"')) -WorkingDirectory $portable -PassThru -WindowStyle Hidden
$deadline = $start.AddSeconds(40)
$markers = @()
$logFiles = @()
do {
    $logFiles = @(Get-ChildItem -LiteralPath $portable -File -Filter '*.log' -Recurse)
    $markers = @($logFiles | Select-String -Pattern 'TJ_RISK_SELFTEST checked=\d+ failed=\d+' -AllMatches |
        ForEach-Object { $_.Matches.Value } | Select-Object -Unique)
    if ($child.HasExited) { break }
    Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)

$timedOut = !$child.HasExited
if ($timedOut) {
    # Kill only the process created for this run. Never address the shared terminal.
    $child.Kill()
    $child.WaitForExit()
}
foreach ($log in $logFiles) {
    $relative = [IO.Path]::GetRelativePath($portable, $log.FullName)
    $destination = Join-Path $evidence $relative
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath $log.FullName -Destination $destination
}
$report = Join-Path $portable 'harness.htm'
if (Test-Path -LiteralPath $report) { Copy-Item -LiteralPath $report -Destination $evidence }
$tickMarkers = @($logFiles | Select-String -Pattern 'TJ_RISK_TICKS seen=\d+ valid_bid_ask=\d+' -AllMatches |
    ForEach-Object { $_.Matches.Value } | Select-Object -Unique)
$realTickEvidence = @($logFiles | Select-String -Pattern 'real ticks (begin|available)|real ticks based|based on real ticks' -List).Count -gt 0
$validTicks = $tickMarkers.Count -eq 1 -and $tickMarkers[0] -match 'seen=[1-9]\d* valid_bid_ask=[1-9]\d*$'
$success = !$timedOut -and $markers.Count -eq 1 -and $markers[0] -match 'checked=[1-9]\d* failed=0$' -and
    (!$RealTickSmoke -or ($realTickEvidence -and $validTicks))
[ordered]@{
    evidence_type = $evidenceType
    utc = $start.ToUniversalTime().ToString('o')
    binary_sha256 = $expected[0].hash
    terminal_version = (Get-Item -LiteralPath $terminal).VersionInfo.FileVersion
    tester_model = $model
    timeout = $timedOut
    success = $success
    journal_markers = $markers
    tick_markers = $tickMarkers
    tester_real_tick_log_detected = $realTickEvidence
    logs_captured = $logFiles.Count
    report_captured = (Test-Path -LiteralPath $report)
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'manifest.json') -Encoding utf8
if (!$success) { throw "No completed $evidenceType pass was verified. Evidence directory: $evidence" }
Write-Output "$($markers[0]) [$evidence]"
