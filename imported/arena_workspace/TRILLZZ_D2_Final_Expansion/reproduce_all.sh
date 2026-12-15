#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest -v test_factory
(cd engine && python -m unittest -v test_original_d1 test_d2)
python factory.py --reproduce
python factory.py --reproduce --batch candidates/batch_02.json --spec 02_FROZEN_AUCTION_BATCH.md --outdir outputs/batch_02
python factory.py --reproduce --batch candidates/batch_03.json --spec 03_FROZEN_AUCTION_DEMAND.md --outdir outputs/batch_03
python factory.py --reproduce --batch candidates/batch_04.json --spec 04_FROZEN_OIL.md --outdir outputs/batch_04
python -m unittest -v test_expansion
python expansion.py
python causal_rebuild.py
python build_cumulative.py
