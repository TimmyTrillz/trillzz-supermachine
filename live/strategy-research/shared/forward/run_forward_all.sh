#!/bin/bash
# Weekly forward shadow pass (NO ORDERS). $1 = MT5 export dir (TRZ_FWD: *_M15_FWD.csv + CALENDAR_HIGH.csv), $2 = Yahoo daily FX dir.
# Order matters: forward_m15 writes the 2025+ pip-value conversion table (fx_costs v3) that the others use.
set -e; H=$(dirname "$(readlink -f "$0")"); OUT=${3:-$H}
python "$H/forward_m15.py" "$1" --out "$OUT"
python "$H/forward_b.py" "$1" --out "$OUT"
python "$H/forward.py" "$2" --out "$OUT"
python "$H/dashboard.py" --data "$1" --ledgers "$OUT" --out /mnt/project-files/chatgpt-share/FORWARD_DASHBOARD.md
