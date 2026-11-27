"""Analyze forward data only when the frozen cross-market preflight passed."""
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ART=HERE/"artifacts"
preflight=json.loads((ART/"preflight-manifest.json").read_text())
if not preflight["open_outcome_windows"] or not all(preflight["gates"].values()):
    raise SystemExit("Frozen preflight failed. There are no return estimates.")
spec=importlib.util.spec_from_file_location("cash_summary",HERE.parent/"cash-open-study/summarize.py")
summary=importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary)
summary.ART=ART
summary.main()
