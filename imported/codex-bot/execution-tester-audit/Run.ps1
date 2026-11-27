param(
    [ValidateSet('baseline','instrumented','minimum')] [string]$Scenario = 'baseline',
    [string]$DemoData = (Join-Path $env:APPDATA 'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075'),
    [switch]$PrepareOnly
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tag = 'v1-exec-' + $Scenario + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$lab = Join-Path $root ".mt5/$tag"
$source = Join-Path $root '.mt5'
$data = 'Bases/MetaQuotes-Demo'
foreach ($path in @('config','MQL5/Experts','MQL5/Files','MQL5/Profiles/Tester',"$data/history/EURUSD","$data/ticks/EURUSD")) {
    New-Item -ItemType Directory -Path (Join-Path $lab $path) -Force | Out-Null
}
foreach ($file in @('terminal64.exe','MetaEditor64.exe','metatester64.exe','config/servers.dat','config/agents.dat')) {
    Copy-Item -LiteralPath (Join-Path $source $file) -Destination (Join-Path $lab $file)
}
Copy-Item -LiteralPath (Join-Path $source "$data/symbols") -Destination (Join-Path $lab $data) -Recurse
foreach ($name in @('2023.hcc','2024.hcc','2025.hcc')) {
    Copy-Item -LiteralPath (Join-Path $source "$data/history/EURUSD/$name") -Destination (Join-Path $lab "$data/history/EURUSD")
}
foreach ($name in @('202501.tkc','202502.tkc','202503.tkc')) {
    Copy-Item -LiteralPath (Join-Path $source "$data/ticks/EURUSD/$name") -Destination (Join-Path $lab "$data/ticks/EURUSD")
}
Copy-Item -LiteralPath (Join-Path $root 'artifacts/stellar-news.csv') -Destination (Join-Path $lab 'MQL5/Files')

$preset = Get-Content -LiteralPath (Join-Path $root 'native-phase1.ini') -Raw
$preset = $preset.Replace('2025.09.10','2025.04.01').Replace('stellar-v1-native-phase1-baseline',$tag).Replace('stellar-v1-phase1-baseline.csv',"$tag.csv")
$safePrefix = "[Common]`r`nServer=MetaQuotes-Demo`r`nProxyEnable=1`r`nProxyType=2`r`nProxyAddress=127.0.0.1:9`r`n[Experts]`r`nAllowLiveTrading=0`r`nEnabled=0`r`n"
if ($Scenario -eq 'baseline') {
    Copy-Item -LiteralPath (Join-Path $root 'StellarLiteORB.ex5') -Destination (Join-Path $lab 'MQL5/Experts')
} else {
    Copy-Item -LiteralPath (Join-Path $source 'MQL5/Include') -Destination (Join-Path $lab 'MQL5') -Recurse
    $expert = Join-Path $lab 'MQL5/Experts/ExecutionProbe.mq5'
    python -B (Join-Path $PSScriptRoot 'build_probe.py') (Join-Path $root 'StellarLiteORB.mq5') $expert
    if ($LASTEXITCODE -ne 0) { throw 'Probe generation failed.' }
    $compile = Start-Process -FilePath (Join-Path $lab 'MetaEditor64.exe') -WorkingDirectory $lab -ArgumentList '/portable',('/compile:"' + $expert + '"'),'/log:compile.log' -WindowStyle Hidden -Wait -PassThru
    if (!(Test-Path -LiteralPath ($expert -replace '\.mq5$','.ex5'))) { throw "Probe compilation failed in $lab. Exit code $($compile.ExitCode)." }
    $preset = $preset.Replace('StellarLiteORB.ex5','ExecutionProbe.ex5')
    $minimum = if ($Scenario -eq 'minimum') { '0.20' } else { '0.00' }
    $restart = if ($Scenario -eq 'instrumented') { 'true' } else { 'false' }
    $preset = $preset.TrimEnd() + "`r`nAuditMinimumLot=$minimum`r`nAuditRestart=$restart`r`n"
}
$split = $preset -split '\[TesterInputs\]', 2
$preset = $split[0].Replace('Leverage=100','Leverage=1:100').Replace('[Tester]',"[Tester]`r`nExpertParameters=$Scenario.set")
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.set") -Value ($split[1].Trim()) -Encoding ascii
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "$Scenario.set") -Destination (Join-Path $lab 'MQL5/Profiles/Tester')
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.ini") -Value ($safePrefix + $preset) -Encoding ascii
Write-Output "Tester directory $lab"
if ($PrepareOnly) { return }

# Use a previously verified MetaQuotes demo login for tester symbol metadata.
$venueJournal = Get-ChildItem -LiteralPath (Join-Path $DemoData 'logs') -Filter '*.log' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5
$match = $venueJournal | ForEach-Object { Select-String -LiteralPath $_.FullName -Pattern "'(\d+)': authorized on MetaQuotes-Demo through" | Select-Object -Last 1 } | Select-Object -First 1
if (!$match -or !(Test-Path -LiteralPath (Join-Path $DemoData 'Bases/MetaQuotes-Demo'))) { throw 'No verified MetaQuotes-Demo login in the specified terminal journals.' }
$demoLogin = $match.Matches[0].Groups[1].Value
$runtimeConfig = Join-Path $lab 'test.ini'
$accountCache = Join-Path $lab 'config/accounts.dat'
try {
    Set-Content -LiteralPath $runtimeConfig -Value ($safePrefix.Replace('Server=MetaQuotes-Demo',"Server=MetaQuotes-Demo`r`nLogin=$demoLogin") + $preset) -Encoding ascii
    Copy-Item -LiteralPath (Join-Path $DemoData 'config/accounts.dat') -Destination $accountCache
    $process = Start-Process -FilePath (Join-Path $lab 'terminal64.exe') -WorkingDirectory $lab -ArgumentList '/portable','/config:test.ini' -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(150000)) {
        Stop-Process -Id $process.Id
        throw "The isolated tester did not shut down in 150 seconds. Inspect $lab."
    }
} finally {
    Remove-Item -LiteralPath $accountCache,$runtimeConfig -ErrorAction SilentlyContinue
}
$journal = Get-ChildItem -LiteralPath (Join-Path $lab 'Tester/logs') -Filter '*.log' -File | Select-Object -First 1
if (!$journal) { throw "No native tester journal in $lab. Terminal exit code $($process.ExitCode)." }
Copy-Item -LiteralPath $journal.FullName -Destination (Join-Path $PSScriptRoot "$Scenario.log")
$common = Join-Path $env:APPDATA 'MetaQuotes/Terminal/Common/Files'
$audit = Join-Path $common "$tag.csv"
if (Test-Path -LiteralPath $audit) { Copy-Item -LiteralPath $audit -Destination (Join-Path $PSScriptRoot "$Scenario.csv") }
if (!(Select-String -LiteralPath $journal.FullName -Pattern 'automatic testing finished' -Quiet)) { throw "No successful tester completion in $($journal.FullName)." }
