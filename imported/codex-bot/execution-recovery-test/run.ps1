param(
    [ValidateSet('restart','minimum')] [string]$Scenario = 'restart',
    [switch]$PrepareOnly,
    [switch]$SynchronizeDemo,
    [switch]$NormalMode,
    [string]$DemoData = (Join-Path $env:APPDATA 'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075')
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root '.mt5'
$tag = 'orb-recovery-' + $Scenario + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$lab = Join-Path $source $tag
$dataFolder = $lab
$exe = Join-Path $lab 'terminal64.exe'
$venue = 'Bases/MetaQuotes-Demo'
foreach ($path in @('config','MQL5/Experts','MQL5/Files','MQL5/Profiles/Tester',"$venue/history/EURUSD","$venue/ticks/EURUSD")) {
    New-Item -ItemType Directory -Path (Join-Path $lab $path) -Force | Out-Null
}
foreach ($file in @('terminal64.exe','MetaEditor64.exe','metatester64.exe','config/servers.dat')) {
    Copy-Item -LiteralPath (Join-Path $source $file) -Destination (Join-Path $lab $file)
}
Copy-Item -LiteralPath (Join-Path $source 'MQL5/Include') -Destination (Join-Path $lab 'MQL5') -Recurse
Copy-Item -LiteralPath (Join-Path $source "$venue/symbols") -Destination (Join-Path $lab $venue) -Recurse
$barCache = Join-Path $source "$venue/history/EURUSD"
foreach ($year in (Get-ChildItem -LiteralPath $barCache -File -Filter '*.hcc' | Where-Object { $_.BaseName -match '^\d{4}$' -and [int]$_.BaseName -le 2025 })) {
    Copy-Item -LiteralPath $year.FullName -Destination (Join-Path $lab "$venue/history/EURUSD")
}
foreach ($name in @('202501.tkc','202502.tkc','202503.tkc')) {
    Copy-Item -LiteralPath (Join-Path $source "$venue/ticks/EURUSD/$name") -Destination (Join-Path $lab "$venue/ticks/EURUSD")
}
Copy-Item -LiteralPath (Join-Path $root 'artifacts/stellar-news.csv') -Destination (Join-Path $lab 'MQL5/Files')
$expert = Join-Path $lab 'MQL5/Experts/StellarLiteORBRecovery.mq5'
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'StellarLiteORBRecovery.mq5') -Destination $expert
$build = Start-Process -FilePath (Join-Path $lab 'MetaEditor64.exe') -WorkingDirectory $lab -ArgumentList '/portable',('/compile:"' + $expert + '"'),'/log:compile.log' -WindowStyle Hidden -Wait -PassThru
$compileLog = Join-Path $lab 'compile.log'
if (!(Test-Path -LiteralPath $compileLog)) { throw "MetaEditor produced no compile log. Exit $($build.ExitCode) in $lab." }
Get-Content -LiteralPath $compileLog -Tail 6 | Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario-compile.log") -Encoding utf8
if (!(Test-Path -LiteralPath ($expert -replace '\.mq5$','.ex5'))) { throw "Compilation failed. See $Scenario-compile.log." }

$restart = if ($Scenario -eq 'restart') { 'true' } else { 'false' }
$minimum = if ($Scenario -eq 'minimum') { '0.20' } else { '0.0' }
$parts = (Get-Content -LiteralPath (Join-Path $root 'native-phase1.ini') -Raw) -split '\[TesterInputs\]',2
$inputs = $parts[1].Trim().Replace('stellar-v1-phase1-baseline.csv',"$tag.csv") + "`r`nTestRestarts=$restart`r`nTestMinimumLot=$minimum"
$settings = $parts[0].Replace('[Tester]',"[Tester]`r`nExpertParameters=$Scenario.set").Replace('Leverage=100','Leverage=1:100').Replace('StellarLiteORB.ex5','StellarLiteORBRecovery.ex5').Replace('2025.09.10','2025.04.01').Replace('stellar-v1-native-phase1-baseline',$tag)
$safety = "[Common]`r`nServer=MetaQuotes-Demo`r`nProxyEnable=1`r`nProxyType=2`r`nProxyAddress=127.0.0.1:9`r`n[Experts]`r`nAllowLiveTrading=0`r`nEnabled=0`r`n"
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.set") -Value $inputs -Encoding ascii
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.ini") -Value ($safety+$settings) -Encoding ascii
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "$Scenario.set") -Destination (Join-Path $lab 'MQL5/Profiles/Tester')
Write-Output "Prepared $lab"
if ($PrepareOnly) { return }

if ($NormalMode) {
    # Main mode gives this disposable executable its own hashed terminal and local agent directories.
    $terminalRoot = Join-Path $env:APPDATA 'MetaQuotes/Terminal'
    $bootstrapIni = Join-Path $lab 'bootstrap.ini'
    Set-Content -LiteralPath $bootstrapIni -Value $safety -Encoding ascii
    $boot = Start-Process -FilePath $exe -WorkingDirectory $lab -ArgumentList ('/config:"' + $bootstrapIni + '"') -WindowStyle Hidden -PassThru
    $isolatedData = $null
    try {
        $deadline = [datetime]::UtcNow.AddSeconds(45)
        do {
            $isolatedData = Get-ChildItem -LiteralPath $terminalRoot -Directory | Where-Object Name -Match '^[0-9A-F]{32}$' | ForEach-Object {
                $origin = Join-Path $_.FullName 'origin.txt'
                if ((Test-Path -LiteralPath $origin) -and (Get-Content -LiteralPath $origin -Raw).Trim().TrimEnd('\') -eq $lab) { $_ }
            } | Select-Object -First 1
            if (!$isolatedData) { Start-Sleep -Milliseconds 500 }
        } until ($isolatedData -or $boot.HasExited -or [datetime]::UtcNow -ge $deadline)
    } finally {
        if (!$boot.HasExited) {
            if (!$boot.CloseMainWindow() -or !$boot.WaitForExit(4000)) { Stop-Process -Id $boot.Id }
        }
    }
    if (!$isolatedData) { throw 'The isolated main-mode terminal did not register its data folder.' }
    $dataFolder = $isolatedData.FullName
    foreach ($folder in @('config','Bases','MQL5')) {
        $destination = Join-Path $dataFolder $folder
        New-Item -ItemType Directory -Path $destination -Force | Out-Null
        Get-ChildItem -LiteralPath (Join-Path $lab $folder) | Copy-Item -Destination $destination -Recurse -Force
    }
    Write-Output "Isolated main-mode data $dataFolder"
}

# Read only the previously authorized demo identity. Never load chart profiles or bot files.
$logFolder = Join-Path $DemoData 'logs'
$journal = Get-ChildItem -LiteralPath $logFolder -Filter '*.log' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5
$identity = $journal | ForEach-Object { Select-String -LiteralPath $_.FullName -Pattern "'(\d+)': authorized on MetaQuotes-Demo through" | Select-Object -Last 1 } | Select-Object -First 1
if (!$identity -or !(Test-Path -LiteralPath (Join-Path $DemoData $venue))) { throw 'No previously verified MetaQuotes-Demo profile.' }
$login = $identity.Matches[0].Groups[1].Value
$runtime = Join-Path $lab 'test.ini'
$cache = Join-Path $dataFolder 'config/accounts.dat'
$timedOut = $false
$timeout = if ($SynchronizeDemo) { 420000 } else { 120000 }
$runtimeSafety = $safety.Replace('Server=MetaQuotes-Demo',"Server=MetaQuotes-Demo`r`nLogin=$login")
if ($SynchronizeDemo) { $runtimeSafety = $runtimeSafety.Replace('ProxyEnable=1','ProxyEnable=0') }
try {
    Copy-Item -LiteralPath (Join-Path $DemoData 'config/accounts.dat') -Destination $cache
    Set-Content -LiteralPath $runtime -Value ($runtimeSafety+$settings) -Encoding ascii
    $arguments = if ($NormalMode) { @('/config:"' + $runtime + '"') } else { @('/portable','/config:test.ini') }
    $process = Start-Process -FilePath $exe -WorkingDirectory $lab -ArgumentList $arguments -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit($timeout)) { $timedOut = $true; Stop-Process -Id $process.Id }
} finally {
    Remove-Item -LiteralPath $runtime,$cache -ErrorAction SilentlyContinue
}

$terminalLogs = Get-ChildItem (Join-Path $dataFolder 'logs'),(Join-Path $dataFolder 'Tester/logs') -Filter '*.log' -File -ErrorAction SilentlyContinue | Where-Object BaseName -Match '^\d{8}$'
$testerJournals = $terminalLogs | Where-Object { $_.Directory.Parent.Name -eq 'Tester' }
if ($testerJournals) {
    $testerJournals | Sort-Object Name | ForEach-Object {
        Get-Content -LiteralPath $_.FullName | ForEach-Object { $_ -replace "'\d+'","'[demo-login]'" }
    } | Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario-journal.log") -Encoding utf8
}
$evidence = foreach ($log in $terminalLogs) {
    "[$($log.Directory.Name) / $($log.Name)]"
    Select-String -LiteralPath $log.FullName -Pattern 'Tester|AutoTesting|VERIFY |RECOVERY |real ticks absent' | ForEach-Object { $_.Line -replace "'\d+'","'[demo-login]'" }
}
$finished = [bool]($evidence -match 'automatic testing finished')
$passed = [bool]($evidence -match 'VERIFY summary pass=1 ')
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario-native.log") -Value (@($evidence) + "Runner synchronized_demo=$SynchronizeDemo normal_mode=$NormalMode timed_out=$timedOut tester_finished=$finished assertions_passed=$passed") -Encoding utf8
if (!$finished) { throw "MT5 did not complete the native test. See $Scenario-native.log." }
if (!$passed) { throw "The native assertions did not pass. See $Scenario-native.log." }
