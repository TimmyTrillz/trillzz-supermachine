param([string]$Name)
# copy sandbox outputs and journals (account, login and IP lines removed) after a run
$O='C:\Users\joshp\trillzz-shared\ea_test_A13\out'; $R="$env:APPDATA\MetaQuotes\Tester\D0E8209F77C8CF37AD8BF550E51FF075"; $D="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
$src=Get-ChildItem "$R\Agent-*\MQL5\Files\TRZ_PAPER\paper_log.csv" | sort LastWriteTime | select -Last 1
New-Item -ItemType Directory -Force "$O\$Name","$O\logs" | Out-Null
Copy-Item "$($src.DirectoryName)\*" "$O\$Name" -Force
$day=Get-Date -Format yyyyMMdd; $ag=$src.Directory.Parent.Parent.Parent
foreach($p in @(@("$($ag.FullName)\logs\$day.log","agent_$Name.log"),@("$D\Tester\logs\$day.log","tester_$Name.log"))){
 (Get-Content $p[0] -Encoding Unicode) | ? { $_ -notmatch '\tNetwork\t|login|authoriz|account|\d{8,}' -or $_ -match 'Startup' } | ? { $_ -notmatch "'\d{6,}'" } | Set-Content "$O\logs\$($p[1])" -Encoding utf8 }
"saved from $($ag.Name)"
