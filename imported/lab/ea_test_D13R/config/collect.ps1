param([string]$Name,[datetime]$Since)
# D13R copy of A13 collect.ps1 + freshness check: refuse to copy a paper_log older than this run's start
$O='C:\Users\joshp\trillzz-shared\ea_test_D13R\out'; $R="$env:APPDATA\MetaQuotes\Tester\D0E8209F77C8CF37AD8BF550E51FF075"; $D="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
$src=Get-ChildItem "$R\Agent-*\MQL5\Files\TRZ_PAPER\paper_log.csv" | sort LastWriteTime | select -Last 1
New-Item -ItemType Directory -Force "$O\$Name","$O\logs" | Out-Null
if(-not $src -or $src.LastWriteTime -lt $Since){ "NO FRESH OUTPUT for $Name (latest paper_log: $($src.FullName) $($src.LastWriteTime))" | Set-Content "$O\$Name\NO_OUTPUT.txt"; "no fresh output" }
else { Copy-Item "$($src.DirectoryName)\*" "$O\$Name" -Force; "saved from $($src.Directory.Parent.Parent.Parent.Name)" }
$day=Get-Date -Format yyyyMMdd
$ag=Get-ChildItem "$R" -Directory -Filter 'Agent-*' | sort LastWriteTime | select -Last 1
foreach($p in @(@("$($ag.FullName)\logs\$day.log","agent_$Name.log"),@("$D\Tester\logs\$day.log","tester_$Name.log"))){
 if(Test-Path $p[0]){ (Get-Content $p[0] -Encoding Unicode) | ? { $_ -notmatch '\tNetwork\t|login|authoriz|account|\d{8,}' -or $_ -match 'Startup' } | ? { $_ -notmatch "'\d{6,}'" } | Set-Content "$O\logs\$($p[1])" -Encoding utf8 } }
