# D13R chain. Each item "Name|SeedKind|Seed": SeedKind = none | A13 (ea_test_A13\out\<Seed>, read only) | D13R (ea_test_D13R\out\<Seed>) | kit (ea_test_D13R\seeds\<Seed>)
# Copies state.csv/acted.csv (whichever exist) into the terminal's MQL5\Files\TRZ_PAPER for the run and removes them afterwards.
param([string[]]$Runs)
# D13R fixes 2026-12-15: (1) split comma-joined -Runs; (2) loop var $f clobbered $F (case-insensitive) so seeds went to the cwd; (3) cleanup removes only the per-run folder; (4) missing seed dir aborts
$B='C:\Users\joshp\trillzz-shared'; $T="$B\ea_test_D13R"; $F="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Files\TRZ_PAPER"
$Runs=@($Runs | % { $_ -split ',' } | ? { $_ })   # D13R fix 2026-12-15: -File passes the list as one comma-joined string
if(Test-Path $F){ 'ABORT: live Files\TRZ_PAPER already exists, not touched'; exit 5 }
foreach($r in $Runs){
 $n,$kind,$seed=$r -split '\|'; "##### $n (seed: $kind $seed)"
 $dir=$null; if($kind -eq 'A13'){$dir="$B\ea_test_A13\out\$seed"} elseif($kind -eq 'D13R'){$dir="$T\out\$seed"} elseif($kind -eq 'kit'){$dir="$T\seeds\$seed"}
 if($dir){ if(!(Test-Path $dir)){ "SEED DIR MISSING: $dir"; exit 6 }; New-Item -ItemType Directory $F | Out-Null; foreach($sf in 'state.csv','acted.csv'){ if(Test-Path "$dir\$sf"){ Copy-Item "$dir\$sf" "$F\$sf" } }; Get-ChildItem $F | % { "seeded $($_.Name) $((Get-FileHash $_.FullName).Hash)" } }
 $t0=Get-Date
 $o=powershell -NoProfile -ExecutionPolicy Bypass -File "$T\config\run_tester.ps1" -Name $n -MaxMin 240
 New-Item -ItemType Directory -Force "$T\out\logs" | Out-Null
 $o | Set-Content "$T\out\logs\launcher_$n.txt" -Encoding utf8; $o
 if($dir -and (Test-Path $F)){ Remove-Item $F -Recurse -Force }   # D13R fix: removes only the per-run folder this script created
 if(-not ($o -match '^exited normally')){ 'STOPPING'; exit 1 }
 powershell -NoProfile -ExecutionPolicy Bypass -File "$T\config\collect.ps1" -Name $n -Since $t0.ToString("o"); Start-Sleep 5 }



