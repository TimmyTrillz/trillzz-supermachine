#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest -v test_research20 test_risk
python research20.py
python risk_scenarios.py > outputs/risk_scenarios_print.txt
python lot_feasibility.py
python build_ledger.py
