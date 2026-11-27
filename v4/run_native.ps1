param(
    [Parameter(Mandatory)] [string]$TerminalData,
    [ValidateSet('baseline','stress')] [string]$Scenario = 'baseline',
    [string]$Terminal = 'C:/Program Files/MetaTrader 5/terminal64.exe'
)
$ErrorActionPreference = 'Stop'
$common = Join-Path (Split-Path -Parent $TerminalData) 'Common/Files'
if (!(Test-Path (Join-Path $TerminalData 'bases/MetaQuotes-Demo'))) {
    throw 'Use the MetaQuotes-Demo data directory.'
}
Copy-Item (Join-Path $PSScriptRoot 'StellarEURUSDOverlap.ex5') (Join-Path $TerminalData 'MQL5/Experts/StellarEURUSDOverlap.ex5') -Force
Copy-Item (Join-Path $PSScriptRoot '../artifacts/stellar-news.csv') (Join-Path $TerminalData 'MQL5/Files/stellar-news.csv') -Force
$tag = 'stellar-v4-overlap-' + $Scenario + '-' + [DateTime]::UtcNow.ToString('yyyyMMddHHmmssfff')
$preset = Get-Content (Join-Path $PSScriptRoot "presets/$Scenario.ini") -Raw
$preset = $preset -replace '(?m)^Report=[^\r\n]+',"Report=$tag" -replace '(?m)^AuditFile=[^\r\n]+',"AuditFile=$tag.csv"
$config = Join-Path ([IO.Path]::GetTempPath()) "$tag.ini"
Set-Content -LiteralPath $config $preset -Encoding ascii
$started = [datetime]::Now
$process = Start-Process -FilePath $Terminal -ArgumentList ('/config:' + $config) -WindowStyle Hidden -Wait -PassThru
$out = Join-Path $PSScriptRoot 'artifacts'
Copy-Item -LiteralPath $config -Destination (Join-Path $out "native-$Scenario.ini") -Force
$audit = Join-Path $common "$tag.csv"
if ($process.ExitCode -ne 0 -or !(Test-Path $audit) -or (Get-Item $audit).Length -eq 0) {
    throw "MT5 did not complete the tester run. Exit code $($process.ExitCode). Check for an open terminal."
}
Copy-Item -LiteralPath $audit -Destination (Join-Path $out "native-$Scenario.csv") -Force
$log = Get-ChildItem (Join-Path $TerminalData 'Tester/logs') -Filter '*.log' -File |
    Where-Object LastWriteTime -GE $started | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($log) {
    Select-String -LiteralPath $log.FullName -Pattern 'real ticks absent|ticks, .* bars generated|final balance|automatic testing finished|SpreadMultiplier=|AuditFile=' |
        Select-Object -Last 8 | ForEach-Object Line | Set-Content (Join-Path $out "native-$Scenario.log")
}
Write-Output "Completed native $Scenario ($((Get-Item $audit).Length) bytes)"

