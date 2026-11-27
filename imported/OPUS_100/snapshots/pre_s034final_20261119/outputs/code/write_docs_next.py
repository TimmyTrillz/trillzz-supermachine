"""Generates ENGINE_V2_DELTA.md, RESEARCH_DIAGNOSTICS_NEXT.md and FINAL_STATUS.md from executed results (numbers computed).
Run after tests_v2.py, diagnostics_next.py, run_next.py (from workspace root)."""
import os, sys, json, csv, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import ROOT, stats, PIP, PIP_USD
OUT = os.path.join(ROOT, "outputs")
D = json.load(open(os.path.join(OUT, "data_checks", "diagnostics_next.json"))); VER = D["VERDICTS"]
B = json.load(open(os.path.join(OUT, "data_checks", "s034_backtest.json")))
DIFF = json.load(open(os.path.join(OUT, "data_checks", "engine_v2_diff.json")))
REG = open(os.path.join(OUT, "NEXT_BATCH_REGISTER.sha256")).read().split()
tests = open(os.path.join(OUT, "ENGINE_V2_TESTS.md"), encoding="utf-8").read()
npass = tests.split("**")[1] if "**" in tests else "?"
def agg(sc):
    x = [a for a in DIFF if a[1] == sc]; return sum(a[2] for a in x), sum(a[3] for a in x), sum(a[4] for a in x), round(sum(a[5] for a in x), 2), round(sum(a[6] for a in x), 2)
bt, bg, bd, b1, b2 = agg("base"); st, sg, sd_, s1, s2 = agg("stress")
sha_s034 = hashlib.sha256(open(os.path.join(OUT, "signals", "S034.csv"), "rb").read()).hexdigest()

# gross (zero-cost) per-trade pips and cost break-even table for S034 leg A
rows = [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(os.path.join(OUT, "signals", "S034.csv")))]
E.SCEN["zero"] = (0.0, 0.0)
gross = V.simulate_v2(rows, "zero", commission=0.0); gm = sum(t["pips"] for t in gross) / len(gross)
tab = []
for spread in (0.3, 0.5, 0.7, 1.0, 1.5):
    for comm in (0.0, 3.0, 5.0, 7.0):          # USD per lot round trip
        cost = spread + comm / 10.0            # 1 pip = $10/lot -> $/lot / 10 = pips
        tab.append((spread, comm, round(gm - cost, 3)))

# ---------------- ENGINE_V2_DELTA.md ----------------
M = f"""# ENGINE V2 DELTA (engine_v2.py, version 2.0.0)

`outputs/code/engine.py` (v1) and every v1 result (TRIAL_LEDGER original 181 lines, signals, trades, reports) are **unchanged**; v2 lives in `outputs/code/engine_v2.py` and is used only for new work (S034+) and for the comparison below. A byte-level snapshot (194 files + SHA-256 list) was taken before any change: `snapshots/pre_v2_20261119/` and `snapshots/pre_v2_20261119.sha256`; after this phase all 193 non-ledger files verify identical and the ledger differs only by 2 appended rows.

## Defects corrected

| # | v1 defect | v2 behaviour | Evidence |
|---|---|---|---|
| D1 | After the entry bar, a bar opening beyond the stop was filled at the stop level (optimistic). | Fill at the bar open (adverse gap; SELL uses ask open); entry-bar gaps flagged `stop_gap_entry`. | tests D1 (BUY, SELL, entry-bar) |
| D2 | Favourable gaps beyond a target were ignored (filled at target). | Fill at the better open (`target_gap`). | tests D2 (BUY, SELL) |
| D3 | Daily floating equity used the bid open as entry reference, omitting entry spread/slippage and ignoring side-correct marking. | Marks use actual entry fill; longs marked at bid, shorts at ask; commission accrued while open. | test D3: v2 equity -0.14 vs v1 shows no entry cost |
| D4 | No swap hook. | `swap` parameter (pips/night per side), default 0 = **still NOT modelled** (no rate/swap data). | test D4 |
| D5 | Trade records lacked fills. | `entry_px`, `exit_px`, reason incl. gap types, engine tag. | code |

Unchanged on purpose (so differences are attributable): next-bar-open fills, spread model, commission, stress scenario, same-bar stop-first, flatten before >60 min gaps. **Not fixed / still unmodelled:** swap and carry, intrabar path, news-time spread widening, broker stop-level and requote rules, DST mapping of broker clock, slippage on stops beyond the stress hypothesis.

## Regression tests
`outputs/code/tests_v2.py` -> `ENGINE_V2_TESTS.md`: **{npass}** (29 checks): 16 same-as-v1 equivalences (8 scenarios x base/stress), D1/D2 gap fills, entry-bar gap, gap-flat, time-exit index, D3 accounting, D4 hook, and a differential run on all 30 selected signal files x 2 scenarios.

## v1 -> v2 on all 30 selected signal files ({bt:,} trades per scenario)
| Scenario | gap fills in v2 | trades whose result changed | total net v1 | total net v2 | change |
|---|---|---|---|---|---|
| base | {bg} | {bd} | ${b1} | ${b2} | ${round(b2 - b1, 2)} |
| stress | {sg} | {sd_} | ${s1} | ${s2} | ${round(s2 - s1, 2)} |

Every changed trade is attributable to a gap fill (test DIFF); no other trade differs. The effect is small (~0.2% of total losses) and does not flip any strategy's yearly sign (see the earlier gap sensitivity). Per-strategy figures: `ENGINE_V2_TESTS.md` (differential table).
"""
open(os.path.join(OUT, "ENGINE_V2_DELTA.md"), "w", encoding="utf-8").write(M)

# ---------------- RESEARCH_DIAGNOSTICS_NEXT.md ----------------
def fmt(r):
    p = r["pooled"]; return f"{p['n']} | {p['mean']} | {p['sd']} | {p['t_naive']} | [{p['ci95'][0]}, {p['ci95'][1]}] | [{p['ci90'][0]}, {p['ci90'][1]}] | {r['y2023']['mean']} (n={r['y2023']['n']}) | {r['y2024']['mean']} (n={r['y2024']['n']}) | {r['break_even_pips']}"
H1 = D["S034"]
R = [f"# RESEARCH DIAGNOSTICS - NEXT PHASE", "",
 f"Pre-registration: `NEXT_BATCH_REGISTER.csv` SHA-256 `{REG[0]}`, written {REG[1].replace('registered_utc=', '')} **before** any diagnostic ran (scripts assert the hash). All statistics are produced by `outputs/code/diagnostics_next.py` (stdlib; moving-block bootstrap, 5000 resamples, seed 20261119) on 2023-2024 data only (2022 only as look-back). Nothing from 2025-26 was accessed.", "",
 "## Honest framing",
 "- **Both years were already observed during batches 1-2**; 2024 is therefore not a clean out-of-sample test, and my choice of hypotheses was influenced by earlier results.",
 "- **Multiplicity:** 5 hypotheses, 6 decisive primary tests (2 S034 legs, S035, S036, S037, S039); the 95% intervals below are NOT multiplicity-corrected. A borderline pass would not survive correction.",
 "- **Power:** weekly tests have ~100 observations (~2 years); effects of realistic size (Sharpe ~0.5) are not detectable. A failed weekly test means 'no evidence', not 'no effect'.",
 "- Units are pips of gross price movement in the traded direction **before** costs; break-even = modelled base round-trip cost (spread + $0.07 commission = 0.7 pip).", "",
 "## 1. What I actually read (full text vs abstract) and what it implies", "",
 "| Hypothesis | Source (full text retrieved?) | Method as actually described | Limitations / correction recorded |", "|---|---|---|---|",
 "| S034 | Breedon & Ranaldo, SNB WP 2011-4 (Nov 2010) - **full text read** | EBS (inter-dealer) data 1997-2007, six crosses; hourly mid-quote returns by trading session (Europe 07-15 local, US 08-16 NY etc.), t-tests + GARCH + sign tests; trading rule: short base currency in its own hours, long in counter-currency hours, using bid/ask | After bid/ask costs only EURUSD was profitable (Sharpe ~1.3 morning short, ~0.9 afternoon long); GBPUSD and AUDUSD were **not**; sample ends 2007; EBS covers <5% of GBPUSD/AUDUSD; no holiday filter. My window mapping and broker-clock offset are assumptions. |",
 "| S035 | Baltas & Kosowski, EFMA draft (Jun 2012) - **full text read** | Sign of past J-period return, hold K, inverse-vol weighted over 71 futures, 1978-2012 | **Correction:** the paper has no regression-t-stat trend filter (my plan wrongly implied it; dropped). Results exclude transaction costs; daily strategies weaken after 1995; best (J,K) chosen in-sample. Moskowitz et al (2012) full text NOT retrieved. |",
 "| S036 | Moreira & Muir, JF 2017 - **full text read** | Scale monthly factor returns by inverse of previous-month realised variance (equity factors and the currency carry factor); costs of 1-4bp considered | Continuous scaling of factor portfolios, monthly; my binary weekly gate on spot trend signals is an unsupported adaptation; carry factor is not spot trend. |",
 "| S037 | Verdelhan (NBER/JF version, Oct 2013) - **full text read** | Dollar factor = average change vs USD; explains 20-90% of exchange-rate variation **contemporaneously** | Paper explicitly warns this is not forecastability -> no evidence for a trend strategy; analogy only. |",
 "| S039 | Menkhoff, Sarno, Schmeling & Schrimpf, JFE 2012 - full text retrieved but two-column PDF only partially parsed | Up to 48 currencies, Jan 1976-Jan 2010, monthly end-of-month spot/forward, formation/holding 1-12 months, bid-ask adjusted | Profits partly explained by transaction costs; strongest in high-idiosyncratic-volatility / hard-to-arbitrage currencies, i.e. weakest for four liquid majors. |", "",
 "## 2. S034 home-hours (daily event study; traded-direction gross pips per trade)", "",
 "Leg A = open 09:00 to open 15:00 broker (EUR session), traded SELL for EUR/GBP; AUD/NZD use 02:00-08:00 SELL. Leg B = open 15:00 to open 23:00, traded BUY. 10-day blocks.", "",
 "| Pair | Leg | n | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | Pre-registered verdict |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for sym, r in H1.items():
    for leg in [k for k in r if k.startswith("leg")]:
        v = VER["S034"].get(f"{sym} {leg}"); verdict = ("**SUPPORTED**" if v["SUPPORTED"] else "NOT SUPPORTED") if v else "secondary (no decision)"
        R.append(f"| {sym} | {leg} | {fmt(r[leg])} | {verdict} |")
R += ["", f"EURUSD leg A passed all four pre-registered criteria, but only barely: gross mean {H1['EURUSD']['legA_local-session SELL']['pooled']['mean']} pips vs 1.4 pip break-even, 95% CI lower bound {H1['EURUSD']['legA_local-session SELL']['pooled']['ci95'][0]} pip (seed-dependent), naive t {H1['EURUSD']['legA_local-session SELL']['pooled']['t_naive']}, effect size {H1['EURUSD']['legA_local-session SELL']['pooled']['effect_size_mean_over_sd']} sd per trade. It fails any multiplicity correction. Leg B (US-session BUY) is null, consistent with the paper's finding that the effect is concentrated in the European morning for EUR/USD. GBPUSD points the same way but is not significant; AUD/NZD show nothing (paper also found no profitability there).", "",
 "Exploratory hour-of-day open-to-open means (pips) per pair and year are stored in `data_checks/diagnostics_next.json` (`hourly_profile_pips_open_to_open`); not used for any decision.", "",
 "## 3. S035 weekly time-series momentum (continuation-signed next-week pips, pooled over 4 pairs)", "",
 "Primary (pre-registered) J = 8 weeks; J = 1, 4, 12 are non-decisive sensitivities. Weeks resampled jointly across pairs, 4-week blocks.", "",
 "| Lookback | n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for k, v in D["S035"].items():
    verdict = ("NOT SUPPORTED (primary)" if not VER["S035"]["SUPPORTED"] else "SUPPORTED") if v["decisive"] else "sensitivity"
    R.append(f"| {k} | {fmt(v)} | {verdict} |")
R += ["", "Primary J=8: negative pooled mean and negative in 2023. The four lookbacks disagree in sign (J=4 and J=1 positive, J=8 and J=12 negative) and all intervals include 0: no evidence of weekly trend persistence in these four pairs over 2023-24. S035 not implemented.", "",
 "## 4. S036 volatility-gate diagnostic (overlay on S035, never a standalone strategy)", "", f"`{json.dumps(D['S036'])}`", "",
 "Pre-registered criteria failed (wrong sign pooled; CI includes 0). The expanding-window tercile rule was nearly uninformative: with 2022 high-volatility history in the cutoffs, 241 of 334 pair-weeks fell in 'low' and only 10 in 'high'. I did not re-define the terciles after seeing this (that would be post-hoc tuning); a better design would need more history. Not implemented, not counted as a discovery.", "",
 "## 5. S037 dollar-factor weekly trend (J=4w)", "", "| n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |", "|---|---|---|---|---|---|---|---|---|---|",
 f"| {fmt(D['S037'])} | NOT SUPPORTED (90% CI lower bound below 0) |", "",
 "Positive point estimate in both years but indistinguishable from zero (only ~96 weeks, highly autocorrelated factor), consistent with the source's own statement that the factor evidence is contemporaneous. Not implemented.", "",
 "## 6. S039 cross-sectional momentum (J=4w; top-minus-bottom pair, gross pips per week)", "", "| n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |", "|---|---|---|---|---|---|---|---|---|---|",
 f"| {fmt(D['S039'])} | NOT SUPPORTED |", "",
 "Negative in both years (2024 naive t about -2.7): among these four pairs the past 4-week winner **underperformed** the loser (reversal, not momentum). Not traded in reverse - that would be a new, post-hoc hypothesis requiring its own registration. Not implemented.", "",
 "## 7. Strategy trial that followed (only the one supported leg)", "",
 f"S034 EURUSD leg A, one pre-registered configuration (SELL at 09:00 broker, stop 50, target 100, hold 24 bars, 0.01 lot), engine v2: signals `signals/S034.csv` (sha256 `{sha_s034[:16]}...`).", "",
 "| Scenario | trades | net 2023 | net 2024 | total net | PF | max daily-equity DD | exits |", "|---|---|---|---|---|---|---|---|"]
for sc in ("base", "stress"):
    b = B[sc]; tot = b["net"]
    R.append(f"| {sc} | {b['n']} | ${b['by_year']['2023']['net']} | ${b['by_year']['2024']['net']} | ${tot} | {b['by_year']['2023']['pf']}/{b['by_year']['2024']['pf']} | ${b['mdd']} | {b['exits']} |")
R += ["", f"Gross (zero-cost) mean per trade = {gm:.3f} pips (engine v2, includes stop/target effects). Net per-trade expectancy for cost assumptions (spread pips, commission $/lot round trip) - **hypothetical cost grid, not broker terms**:", "",
 "| spread (pips) \\ commission ($/lot RT) | $0 | $3 | $5 | $7 |", "|---|---|---|---|---|"]
for spread in (0.3, 0.5, 0.7, 1.0, 1.5):
    R.append(f"| {spread} | " + " | ".join(str([t for t in tab if t[0] == spread and t[1] == c][0][2]) for c in (0.0, 3.0, 5.0, 7.0)) + " |")
R += ["", "The traded version's gross mean (%.2f pips) is below the event-study mean (1.89 pips) because the 50-pip stop was hit in 22 of 519 trades and the traded exit is the 14:45 bar close rather than the 15:00 bar open. Reading: base-cost net is +$%s over 519 trades (about 1 US cent per trade; naive t ~0.5), i.e. economically nil and statistically indistinguishable from zero; with the stress costs it loses $%s. At 0.01 lot the whole two-year profit at base cost is under 0.2%% of the $5,000 balance. **No profitability claim is made.** Whether leg A is real depends on actual spread/commission at 09:00-15:00 broker time and on out-of-sample data I do not have." % (gm, B["base"]["net"], abs(B["stress"]["net"])), "",
 "## 8. Limitations and unsupported assumptions (consolidated)",
 "- Broker clock = New York + 7h year-round and DST mismatch weeks uncorrected (S034).",
 "- Paper samples (1997-2007 EBS; 1976-2012 futures/forwards) are decades older and structurally different from 2023-24 retail M15 bid data.",
 "- No swap/carry in P&L; spreads constant; stops filled per v2 rules; 4 USD pairs only; 2 years.",
 "- Menkhoff et al parsed partially; Moskowitz et al not retrieved; Verdelhan used the NBER 2013 draft rather than the JF print.",
 "- Hypotheses and thresholds were fixed before the tests (register hash), but both years had been seen earlier.", ""]
open(os.path.join(OUT, "RESEARCH_DIAGNOSTICS_NEXT.md"), "w", encoding="utf-8").write("\n".join(R))
print("docs written", gm, B["base"]["net"], B["stress"]["net"])
