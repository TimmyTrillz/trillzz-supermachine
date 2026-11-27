"""Project audit 2026-11-26: seals, ledger integrity, and a re-score of EVERY saved signal file (and the 15-year B tests)
at the conservative costs of the trillzz-costs skill. Engines and original results are not modified; outputs go to outputs/audit_20261126/."""
import os, sys, csv, json, hashlib, glob, collections
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E, engine_v2 as V
ROOT = E.ROOT; OUT = os.path.join(ROOT, "outputs"); A = os.path.join(OUT, "audit_20261126"); os.makedirs(A, exist_ok=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
F = {}

# 1. seals
seals = {"REGISTER_15Y.md": "REGISTER_15Y.md.sha256", "PRE_REGISTERED_HYPOTHESES.csv": "PRE_REGISTERED_HYPOTHESES.sha256", "NEXT_BATCH_REGISTER.csv": "NEXT_BATCH_REGISTER.sha256",
         "mirror_gate/T15M_PREREGISTRATION.md": "mirror_gate/T15M_SEAL_SHA256.txt", "premia_gate/CVM_GATE_PREREGISTRATION.md": "premia_gate/CVM_GATE_SEAL_SHA256.txt",
         "account_policy/ACCOUNT_C_POLICY.md": "account_policy/ACCOUNT_C_SEAL_SHA256.txt"}
F["seals"] = {k: (sha(os.path.join(OUT, k)) in open(os.path.join(OUT, v)).read()) for k, v in seals.items()}

# 2. ledger
L = list(csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv"))))
ids = collections.Counter(r["trial_id"] for r in L)
F["ledger"] = dict(rows=len(L), duplicate_trial_ids={k: v for k, v in ids.items() if v > 1}, configs=len({(r["strategy_id"], r["variant"]) for r in L}),
                   empty_decision=[r["trial_id"] for r in L if not r["decision_reason"].strip()][:20], n_empty_decision=sum(1 for r in L if not r["decision_reason"].strip()))

# 3. conservative re-score (trillzz-costs): spreads EURUSD 1.0 AUDUSD 1.2 GBPUSD 1.4 NZDUSD 1.6; slippage 0.3/side base; C14
E.BASE_SPREAD.update({"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6})
E.SCEN["cons"] = (1.0, 0.3); E.SCEN["cons_stress"] = (1.5, 1.0)
def read_sig(p):
    return [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(p))]
rows = []
for p in sorted(glob.glob(os.path.join(OUT, "signals", "S*.csv"))):
    sg = read_sig(p); sid = os.path.basename(p)[:-4]
    t = V.simulate_v2(sg, "cons", commission=0.14); ts = V.simulate_v2(sg, "cons_stress", commission=0.14)
    y = lambda tr, yy: round(sum(x["net"] for x in tr if x["year"] == yy), 2)
    rows.append(dict(strategy=sid, trades=len(t), cons_2023=y(t, "2023"), cons_2024=y(t, "2024"), cons_total=round(sum(x["net"] for x in t), 2),
                     cons_stress_total=round(sum(x["net"] for x in ts), 2), positive_both_years=y(t, "2023") > 0 and y(t, "2024") > 0))
with open(os.path.join(A, "CONSERVATIVE_RESCORE.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
F["conservative_rescore"] = dict(files=len(rows), positive_total=[r["strategy"] for r in rows if r["cons_total"] > 0],
                                 positive_both_years=[r["strategy"] for r in rows if r["positive_both_years"]],
                                 positive_under_stress=[r["strategy"] for r in rows if r["cons_stress_total"] > 0])
json.dump(F, open(os.path.join(A, "audit_findings.json"), "w"), indent=1)
print(json.dumps(F, indent=1))
for r in rows:
    if r["cons_total"] > 0 or r["strategy"] in ("S030", "S034", "S040"): print(r)
