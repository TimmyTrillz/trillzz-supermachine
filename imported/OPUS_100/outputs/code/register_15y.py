"""Freeze the 15-year test register BEFORE any returns are computed (2026-11-26).
Writes outputs/REGISTER_15Y.md + .sha256 and DATA_EXT/MANIFEST_15Y.csv (+ .sha256). Run from the workspace root.
Refuses to overwrite an existing frozen register."""
import os, sys, csv, hashlib, json
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "outputs"); DX = os.path.join(ROOT, "DATA_EXT"); DD = os.path.join(DX, "mt5_demo_2010_2024")
REG = os.path.join(OUT, "REGISTER_15Y.md")
if os.path.exists(REG): sys.exit("REGISTER_15Y.md already frozen; not overwriting")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

# ---- data manifest (no returns computed: only row counts, first/last timestamp, hash) ----
man = []
for f in sorted(os.listdir(DD)):
    if not f.endswith(".csv") or f == "export_log.csv": continue
    p = os.path.join(DD, f); n = 0; first = last = None
    with open(p) as fh:
        next(fh)
        for line in fh:
            n += 1; ts = line[:16]
            if first is None: first = ts
            last = ts
    assert last[:4] <= "2024", f"post-2024 data in {f}"
    man.append([f, f[:6], f[11:15], n, first, last, sha(p)])
mp = os.path.join(DX, "MANIFEST_15Y.csv")
with open(mp, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["file", "symbol", "year", "rows", "first_bar", "last_bar", "sha256"]); w.writerows(man)
open(mp + ".sha256", "w").write(sha(mp) + "  MANIFEST_15Y.csv\n")
src = {l.split()[1].lstrip("*"): l.split()[0] for l in open(os.path.join(DX, "source_sha256_before.txt")) if l.strip()}
mism = [r[0] for r in man if src.get(r[0]) != r[6]]
assert not mism, f"copy differs from source: {mism}"

ledger = list(csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv"))))
M_prior = len({(r["strategy_id"], r["variant"]) for r in ledger})
M_total = M_prior + 3

TEXT = f"""# REGISTER_15Y — frozen before any return was computed (2026-11-26)

Data: MetaQuotes-Demo M15 bid bars, 8 symbols, 2010–2024, copied read-only from TRUE OPUS (`DATA_EXT/mt5_demo_2010_2024`, 120 files,
SHA-256 identical to the source; manifest `DATA_EXT/MANIFEST_15Y.csv`, sha256 `{sha(mp)}`). No 2025–2026 data exists in the copy (asserted).
Broker clock: UTC+2 / UTC+3 on EU daylight-saving dates (verified in ERRATA_C14_EUDST_20261126). Paper only: no orders, no paid data.

Exactly three tests, one configuration each, no optimisation. Nothing below may change after this file is hashed.

## Test A — T15A: multi-day channel breakout with ATR stop (all 8 symbols, 2010–2024)
- Daily bar = all M15 bars sharing one broker date. Dates with fewer than 32 M15 bars (holidays, partial days) are *not valid days*:
  they are skipped for signals and channels, but their M15 bars are still walked for stop checks.
- Signal at the last M15 bar of valid day d: BUY if close_d > highest high of the 20 previous valid days; SELL if close_d < lowest low of the 20 previous valid days.
- ATR20 = simple mean of the daily true range over the 20 valid days ending at d. Initial stop distance = 2 × ATR20 from the entry fill (fixed; no ratchet).
- Entry: first M15 bar at or after 01:00 broker time on the next valid day (avoids the 23:00–00:59 doubled-spread rollover window). BUY fills at ask, SELL at bid.
- Exit (first of): (1) stop, checked on every M15 bar, gap-aware (a bar opening beyond the stop fills at that open), SELL stops on ask = bid + spread;
  (2) trailing channel exit: at the close of any valid day from the entry day on, a long exits if close < lowest low of the previous 10 valid days
  (short: close > highest high of the previous 10) → filled at the first bar ≥ 01:00 of the next valid day;
  (3) time exit after 60 valid days, same fill rule; (4) end of data (last 2024 bar close), flagged `data_end`.
- One position per symbol; no new signal is read until the day after the exit fill. Held through weekends.
- Size 0.01 lot (1,000 base units). Pip = 0.01 for USDJPY, 0.0001 otherwise. USD value of P&L: XXXUSD direct; USDJPY/USDCHF/USDCAD divided by the exit bid; EURGBP × GBPUSD bid at exit.
- Spread assumptions (pips, bid data): EURUSD 0.7, GBPUSD 1.0, AUDUSD 1.0, NZDUSD 1.4 (engine values), USDJPY 0.8, USDCHF 1.2, USDCAD 1.4, EURGBP 1.0 (new, labelled assumptions),
  doubled at broker hours 23 and 0. Sensitivity (reported, not decisive): per-bar spread = max(assumption, recorded `spread_points`/10).
- Swap scenarios (real swaps unknown): SW0 = 0; **SW1 = −0.5 pip per rollover, both directions, ×3 on the Wednesday→Thursday rollover (decisive)**; SW2 = −1.0 pip, same rule.
  A rollover = each change of broker date while the position is open.

## Test B — out-of-time replay of frozen S034 and S040 on 2015–2022 (years never examined in this workspace)
- T15B1 = S034 V1c exactly as recorded in the errata (EU-DST clock): SELL EURUSD at broker 09:00 (London 07:00), exit at NY 08:00 (broker 15:00, 14:00 in US/EU DST mismatch weeks),
  stop 50 pips, target 100 pips, Mon–Fri, engine v2.0.0 unchanged.
- T15B2 = S040 V1c exactly as recorded: BUY GBPUSD at the London 16:00 fix (broker 18:00 all year), exit NY 16:00 (broker 23:00 / 22:00 in mismatch weeks), stop 50, target 100.
- Bars for 2015–2022 are loaded through a Bars-compatible reader; the engine, spread model and fill rules are not changed.

## Common to all tests (C)
- Cost grid: commission C07 = $0.07 and C14 = $0.14 per 0.01-lot round trip; scenarios base and stress (spread ×1.5 + 0.3 pip slippage per side). **Decisive: base, C14 (and SW1 for A).**
- Random-twin null: identical entry bar, exit bar and fill rule, direction drawn at random (p = 0.5), identical costs and swaps; 20,000 twins, seed 20261119.
  One-sided p = share of twins with total net ≥ actual. Because 20,000 twins cannot resolve p below 5e-5, an analytic normal tail (sum of independent two-point variables) is reported beside it; the larger of the two p values is used.
- 10-day moving-block bootstrap of the daily realised-P&L series (5,000 resamples, seed 20261119): 95% CI of total net and P(total ≤ 0).
- Reality Check: Bonferroni over every configuration ever tried in this workspace: M = {M_prior} prior (strategy, variant) pairs in TRIAL_LEDGER.csv + 3 new = **{M_total}**.
  p_RC = min(1, p × {M_total}). (A full White/Hansen RC would need the bootstrap paths of all {M_prior} earlier trials; Bonferroni is the conservative substitute — disclosed deviation.)
  A max-statistic RC across the 3 new tests (twin-null max of standardised totals) is also reported.
- P0 replay (approved policy, unchanged): one chronological shared account across all symbols of the test. A trade is admitted only if, at entry,
  gross notional of open positions + this trade ≤ $1,000 (notional = 1,000 base units in USD at entry), its stop risk ≤ $12.50, open stop risk + this ≤ $25,
  no $50 realised loss on that broker date, and cumulative realised P&L > −$150 (otherwise the account is shut down for good). Realised P&L only (disclosed simplification).

## Decision rule (fixed)
PASS only if ALL hold at the decisive costs: (1) net > 0 in at least 2/3 of calendar years (A: ≥ 10 of 15; B: ≥ 6 of 8);
(2) p_RC < 0.01 against the random-twin null; (3) feasible under P0: the P0 replay admits ≥ 30 trades, never hits the $150 shutdown and has net > 0.
Otherwise REJECT. Unconstrained and P0 results are reported separately. Every result, including failures, is appended to TRIAL_LEDGER.csv.
Known in advance: EURUSD and GBPUSD 0.01 positions exceed the $1,000 notional cap, so T15B1 and T15B2 cannot satisfy (3); they are run as evidence only.
"""
open(REG, "w", encoding="utf-8").write(TEXT)
h = sha(REG); open(REG + ".sha256", "w").write(h + "  REGISTER_15Y.md\n")
print("frozen", h, "M_total", M_total, "files", len(man))
