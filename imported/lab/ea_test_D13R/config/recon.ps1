# Phase 1, read only. Writes ea_test_D13R\recon\*.txt
$B='C:\Users\joshp\trillzz-shared'; $O="$B\ea_test_D13R\recon"; New-Item -ItemType Directory -Force $O | Out-Null
$D="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"; $R="$env:APPDATA\MetaQuotes\Tester\D0E8209F77C8CF37AD8BF550E51FF075"
Get-CimInstance Win32_Process | ? { $_.Name -match 'terminal64|metatester64|metaeditor64|MetaTrader' } | Select ProcessId,Name,CreationDate,CommandLine | Format-List | Out-File "$O\processes.txt"
"processes found: $((Get-Content "$O\processes.txt" | ? {$_ -match 'ProcessId'}).Count)" | Add-Content "$O\processes.txt"
$sec='';$en=$null; foreach($l in Get-Content "$D\config\common.ini"){ if($l -match '^\[(.+)\]'){$sec=$Matches[1]} elseif($sec -eq 'Experts' -and $l -match '^Enabled=(\d)'){$en=$Matches[1]} }; "AlgoTrading Enabled=$en" | Out-File "$O\algo_flag.txt"
$paths=@("$B\ea_test_A13","$D\MQL5\Experts\TRZ_TEST_A13","$D\MQL5\Experts\TRZ_TEST_A","$D\MQL5\Include\TRZ_TESTA13","$D\MQL5\Include\TRZ","$B\ea")
$rows=foreach($p in $paths){ if(Test-Path $p){ Get-ChildItem $p -Recurse -File | % { "{0}`t{1}`t{2:yyyy-MM-dd HH:mm:ss}`t{3}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash,$_.Length,$_.LastWriteTimeUtc,$_.FullName.Replace($env:APPDATA,'%APPDATA%') } } else { "MISSING`t`t`t$p" } }
$rows | Out-File "$O\hashes_sha256.txt" -Encoding utf8
Get-ChildItem "$D\MQL5" -Recurse -Include *.set -File -EA SilentlyContinue | % { "{0}`t{1}`t{2:yyyy-MM-dd HH:mm:ss}`t{3}" -f (Get-FileHash $_.FullName).Hash,$_.Length,$_.LastWriteTimeUtc,$_.FullName.Replace($env:APPDATA,'%APPDATA%') } | Out-File "$O\set_files.txt"
Get-ChildItem "$D\Tester","$R" -Recurse -Include *.set -File -EA SilentlyContinue | % { "{0}`t{1:yyyy-MM-dd HH:mm:ss}`t{2}" -f (Get-FileHash $_.FullName).Hash,$_.LastWriteTimeUtc,$_.FullName.Replace($env:APPDATA,'%APPDATA%') } | Add-Content "$O\set_files.txt"
"Files\TRZ_PAPER exists: $(Test-Path "$D\MQL5\Files\TRZ_PAPER")" | Out-File "$O\sandbox.txt"
Get-ChildItem "$R\Agent-*\MQL5\Files" -Recurse -File -EA SilentlyContinue | % { "{0:yyyy-MM-dd HH:mm:ss}`t{1}`t{2}" -f $_.LastWriteTimeUtc,$_.Length,$_.FullName.Replace($env:APPDATA,'%APPDATA%') } | Add-Content "$O\sandbox.txt"
Get-ChildItem "$B\ea_test_A13" -Recurse -Filter 'report_*' -EA SilentlyContinue | % { "report: $($_.FullName) $($_.Length) $($_.LastWriteTimeUtc)" } | Add-Content "$O\sandbox.txt"
foreach($day in '20261212','20261213','20261214','20261215'){
 foreach($src in @(@("$D\logs\$day.log","terminal_$day.txt"),@("$D\Tester\logs\$day.log","tester_$day.txt"))){
  if(Test-Path $src[0]){ (Get-Content $src[0] -Encoding Unicode) | ? { $_ -notmatch '\tNetwork\t|login|authoriz|account|\d+\.\d+\.\d+\.\d+|\d{8,}' } | ? { $_ -match 'TESTA13|TEST_A13|run2|run5|testing of|automatic testing|Startup|launched|passed|finished|stopped|shutdown|exit|tester_file|Alert|error|failed|cannot' } | Out-File "$O\$($src[1])" -Encoding utf8 } else { "no file" | Out-File "$O\$($src[1])" } } }
Get-ChildItem $R -Directory -Filter 'Agent-*' | % { $a=$_; foreach($day in '20261212','20261213','20261214','20261215'){ $f="$($a.FullName)\logs\$day.log"; if(Test-Path $f){ (Get-Content $f -Encoding Unicode) | ? { $_ -notmatch '\tNetwork\t|login|authoriz|account|\d{8,}' } | ? { $_ -match 'TESTA13|testing of|passed|stopped|error|cannot|tester_file|file added' } | Out-File "$O\agent_$($a.Name)_$day.txt" -Encoding utf8 } } }
"done" | Out-File "$O\DONE.txt"
