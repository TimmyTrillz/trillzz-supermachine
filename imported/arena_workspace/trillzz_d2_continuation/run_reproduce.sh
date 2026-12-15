#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest -v test_continuation
(cd prior_d2 && python -m unittest -v test_original_d1 test_d2)
python run_new.py
python older_diagnostic.py
python alfred_audit.py
python build_scorecards.py
