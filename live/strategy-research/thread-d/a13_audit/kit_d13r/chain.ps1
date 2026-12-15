# D13R chain. Each item "Name|SeedKind|Seed": SeedKind = none | A13 (ea_test_A13\out\<Seed>, read only) | D13R (ea_test_D13R\out\<Seed>) | kit (ea_test_D13R\seeds\<Seed>)
# Copies state.csv/acted.csv (whichever exist) into the terminal's MQL5\Files\TRZ_PAPER for the run and removes them afterwards.
param([string[]]$Runs)
$B='C:\Users\joshp\trillzz-shared'; $T="$B\ea_test_D13R"; $F="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Files\TRZ_PAPER"
if(Test-Path $F){ 'ABORT: live Files\TRZ_PAPER already exists, not touched'; exit 5 }
foreach($r in $Runs){
 $n,$kind,$seed=$r -split '\|'; "##### $n (seed: $kind $seed)"
 $dir=$null; if($kind -eq 'A13'){$dir="$B\ea_test_A13\out\$seed"} elseif($kind -eq 'D13R'){$dir="$T\out\$seed"} elseif($kind -eq 'kit'){$dir="$T\seeds\$seed"}
 if($dir){ New-Item -ItemType Directory $F | Out-Null; foreach($f in 'state.csv','acted.csv'){ if(Test-Path "$dir\$f"){ Copy-Item "$dir\$f" $F } }; Get-ChildItem $F | % { "seeded $($_.Name) $((Get-FileHash $_.FullName).Hash)" } }
 $t0=Get-Date
 $o=powershell -NoProfile -ExecutionPolicy Bypass -File "$T\config\run_tester.ps1" -Name $n -MaxMin 240
 New-Item -ItemType Directory -Force "$T\out\logs" | Out-Null
 $o | Set-Content "$T\out\logs\launcher_$n.txt" -Encoding utf8; $o
 if($dir){ Remove-Item "$F\*" -Force; Remove-Item $F }
 if(-not ($o -match '^exited normally')){ 'STOPPING'; exit 1 }
 powershell -NoProfile -ExecutionPolicy Bypass -File "$T\config\collect.ps1" -Name $n -Since $t0.ToString("o"); Start-Sleep 5 }
