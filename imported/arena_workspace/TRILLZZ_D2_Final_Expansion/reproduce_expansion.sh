#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest -v test_expansion test_factory
python expansion.py
python build_cumulative.py
