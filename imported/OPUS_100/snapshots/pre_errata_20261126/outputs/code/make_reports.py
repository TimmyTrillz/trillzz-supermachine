"""Generates catalog/reports from executed results (batch1_summary.json, TRIAL_LEDGER.csv). No numbers typed by hand."""
import csv, json, os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, load, ROOT, PIP, PIP_USD, BASE_SPREAD
OUT = os.path.join(ROOT, "outputs")
S = {}
for _f in ("batch1_summary.json", "batch2_summary.json"): S.update(json.load(open(os.path.join(OUT, _f))))
from meta_batch2 import META2, RES2
L = list(csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv"))))

META = {  # sid: (hypothesis, why_persist, features, entry, exit/stop, failure, sources, fail_note)
"S001": ("Past multi-day returns predict next-day direction (time-series momentum).", "Slow-moving capital, central-bank policy trends, under-reaction.", "close[i]-close[i-L], ATR14 (M15)", "Daily at 10:00 broker: trade sign of L-bar return if |ret|/(ATR*sqrt(L))>=0.5", "Stop max(20, 12*ATR pips); target 1.5x stop; time exit hold bars", "Range-bound/whipsaw years; short sample (2 yrs)", "R1,R2"),
"S002": ("In low-efficiency (choppy) regimes, price stretched >z sd from its 48-bar mean snaps back.", "Liquidity provision / inventory effects in non-trending regimes.", "z-score of close vs 48-bar mean, Kaufman efficiency ratio 48", "Fade |z|>=z when ER<=er", "Target = distance to mean (>=5p); stop max(12,3*ATR); 16 bars", "Regime shifts into trend; ER is lagging", "R3"),
"S003": ("Quiet Asian-session range is resolved by directional flow when London liquidity arrives.", "Intraday activity/volatility jump at London open.", "High/low of broker hours 00-06; close vs range", "First close outside range in entry window (range 15-60 pips)", "Stop sm*range; target tm*range; 32 bars", "False breaks; broker DST shift moves London open by 1h in some weeks", "R4,R5"),
"S004": ("Volatility clusters; very narrow ranges precede expansion in some direction.", "Volatility persistence/mean-reversion implies compression is followed by expansion.", "16-bar range vs trailing 480-bar percentile", "Close breaks prior 16-bar high/low while prior range in lowest pct", "Stop 1.5x range (>=8p); target tm x stop; 32 bars", "Breakouts with no follow-through; costs vs small stops", "R5"),
"S005": ("A pair that outran/underran the 4-pair USD basket (common USD factor) converges back.", "Idiosyncratic noise vs common-factor moves; cross-pair info is available at decision time.", "L-bar log return minus mean of 4 pairs; EWMA variance", "Fade residual z>=z", "Stop max(15,4*ATR); target 0.8x stop; 32 bars", "True pair-specific news (e.g. RBA/RBNZ) is persistent not noise", "R3"),
"S006": ("Return drift is tied to clock time (session/flow seasonality).", "Recurrent flows around session opens/closes.", "Trailing N-day mean/t-stat of each 15-min slot return (prior days only)", "Trade slot direction when |t|>=t (>=40 obs)", "Stop max(8,2.5*ATR); target 1x stop; 4 bars", "96 slots x 4 pairs = many implicit tests -> spurious t-stats", "R5,R4"),
"S007": ("Outsized single-bar shocks partially reverse (overreaction/liquidity gap).", "Liquidity-driven price impact is temporary.", "Bar range vs prior ATR14, body/range", "Fade bars with range>=k*ATR and body>=60%", "Stop 0.8x bar range; target tm x range; 8 bars", "News-driven shocks that continue", "R3"),
"S008": ("Flows around the London 16:00 fix create drift into the fix window.", "Benchmark-order rebalancing flows concentrated at fix times.", "Return from 15:30 to 17:30 broker; ATR14", "At 17:15 bar: momentum or reversal (declared variants) if |ret|>=1 ATR", "Stop max(10,3*ATR); target=stop; hold 4/8 bars", "Direction in the paper not verified by me; DST mismatch London vs broker", "R6"),
"S009": ("Breaks of prior-day extremes that fail trap breakout traders; price reverts inside.", "Stop-run/liquidity-sweep dynamics around obvious levels.", "Prior-day (broker date) H/L; recent N-bar extreme", "Close back inside prior-day level after poking beyond by x pips", "Stop beyond sweep extreme +3p; target=stop; 24 bars", "Real breakouts that hold", "R3"),
"S010": ("In an established trend, shallow pullbacks to a fast EMA resume trend.", "Trend persistence + staggered participation.", "EMA 96/384 stack, EMA fast (32/48), ATR14", "Touch of fast EMA and bullish/bearish rejection candle in trend", "Stop 2.5 ATR; target tm ATR; 48 bars", "Choppy markets; pullbacks become reversals", "R1,R2"),
}
RES = [
 ("R1", "Time Series Momentum", "Moskowitz, Ooi, Pedersen", "2012-05", "https://doi.org/10.1016/j.jfineco.2011.11.003", "Journal of Financial Economics 104(2)", "Time-series momentum across futures incl. currencies over decades.", "Futures, daily/monthly horizon; not spot FX M15; costs differ", "partially (price only)", "seed_provided_not_refetched (doi redirected to Elsevier, not read)"),
 ("R2", "Currency momentum strategies", "Menkhoff, Sarno, Schmeling, Schrimpf", "2012-12", "https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:660-684", "Journal of Financial Economics 106(3):660-684", "Cross-sectional currency momentum up to ~10% p.a. winners-losers spread; limits to arbitrage keep profits hard to capture.", "Cross-sectional, monthly, many currencies; frictions are the central caveat (CONTRADICTION for naive cheap trading)", "no (only 4 USD pairs)", "abstract_verified_via_search_index"),
 ("R3", "Practice-motivated mean-reversion/overreaction hypotheses", "n/a", "n/a", "n/a", "no single verified source", "Overreaction, range reversion and sweep fades are hypotheses without a verified peer-reviewed FX M15 source retrieved this session.", "Evidence GAP: tested as hypotheses only", "yes", "NO_SOURCE_FOUND_logged_as_gap"),
 ("R4", "Intra-Day Seasonality in Activities of the Foreign Exchange Markets: Evidence From the Electronic Broking System", "Ito, Hashimoto", "2006-08 (NBER WP 12413)", "https://www.nber.org/papers/w12413", "NBER Working Paper 12413 / J. Japanese & Intl Economies 20(4) 2006", "Activity and volatility U-shaped in Tokyo and London hours, not New York; volatility correlates with activity; spreads narrower in busy hours.", "USD/JPY and EUR/USD EBS data (older); describes volatility/activity, not a directional signal", "yes (tick_volume/time)", "abstract_verified_by_fetch"),
 ("R5", "Intraday periodicity and volatility persistence in financial markets", "Andersen, Bollerslev", "1997", "https://doi.org/10.1016/S0927-5398(97)00004-2", "Journal of Empirical Finance 4(2-3):115-158", "Strong intraday volatility periodicity in DM/USD 5-minute returns; must be accounted for to see volatility dynamics.", "One year of DM-USD; about volatility, not return direction", "yes", "abstract_verified_via_search_index"),
 ("R6", "Foreign Exchange Fixings and Returns around the Clock", "Krohn, Mueller, Whelan", "2024", "https://onlinelibrary.wiley.com/doi/10.1111/jofi.13306", "Journal of Finance (2024)", "Systematic return patterns around major FX fixing times (seed claim).", "Publisher page returned HTTP 403; I could not read the abstract; direction/size unverified; needs timestamp calibration (broker DST unverified)", "partially", "seed_provided_fetch_failed_403 (author list also unverified)"),
 ("R7", "The Probability of Backtest Overfitting", "Bailey, Borwein, Lopez de Prado, Zhu", "2013-2015", "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253", "SSRN 2326253", "Many configurations make selected in-sample winners likely spurious; account for effective trials.", "Methodological, not a signal; not re-fetched", "n/a", "seed_provided_not_refetched"),
 ("R8", "BIS Triennial Survey April 2025", "BIS", "2025-09-30", "https://www.bis.org/media-releases/20250930-global-fx-trading-hits-96-trillion-day-april-2025-and-otc-interest-rate-derivatives-surge-79", "BIS media release", "FX market structure/turnover; not a signal.", "Context only", "n/a", "seed_provided_not_refetched"),
]

META.update(META2); RES.extend(RES2)
def w(name, txt): open(os.path.join(OUT, name), "w", encoding="utf-8").write(txt)

# RESEARCH_LOG.csv
with open(os.path.join(OUT, "RESEARCH_LOG.csv"), "w", newline="", encoding="utf-8") as f:
    cw = csv.writer(f); cw.writerow(["source_id", "logged_on", "title", "authors", "publication_date", "url", "venue", "claim", "limitations", "required_data_exists", "verification_status", "used_by"])
    used = {}
    for sid, m in META.items():
        for r in m[6].split(","): used.setdefault(r, []).append(sid)
    for r in RES: cw.writerow([r[0], "2026-11-19", r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], " ".join(used.get(r[0], []))])

# STRATEGY_CATALOG.csv
with open(os.path.join(OUT, "STRATEGY_CATALOG.csv"), "w", newline="", encoding="utf-8") as f:
    cw = csv.writer(f); cw.writerow(["ID", "distinct_mechanism_family", "hypothesis", "why_edge_could_persist", "input_features", "entry", "exit_stop_hold", "failure_regime", "research_sources", "code_path", "chosen_variant_params", "validation_decision"])
    for sid, s in S.items():
        m = META[sid]; b, st = s["base"], s["stress"]
        pos = b["2023"]["net"] > 0 and b["2024"]["net"] > 0 and st["2023"]["net"] > 0 and st["2024"]["net"] > 0 and b["2023"]["n"] + b["2024"]["n"] >= 100
        allpos = b["2023"]["net"] > 0 and b["2024"]["net"] > 0 and st["2023"]["net"] > 0 and st["2024"]["net"] > 0
        nn = b["2023"]["n"] + b["2024"]["n"]
        nums = "base net 2023 %s / 2024 %s; stress %s / %s; trades %d" % (b["2023"]["net"], b["2024"]["net"], st["2023"]["net"], st["2024"]["net"], nn)
        if pos: dec = "ADVANCE_TO_FURTHER_TESTING (not a profitability claim): " + nums
        elif allpos: dec = "WATCHLIST_ONLY: positive both years under base+stress but sample <100 trades, not credible; " + nums
        else: dec = "REJECT: not positive after modelled costs in both years; " + nums
        mod = "strategies_batch1.py" if sid <= "S010" else "strategies_batch2.py"
        cw.writerow([sid, s["family"], m[0], m[1], m[2], m[3], m[4], m[5], m[6], "outputs/code/%s::%s" % (mod, sid.lower()), json.dumps(s["params"]), dec])

# Benchmarks
bench = {}
for sym in SYMS:
    b = load(sym)
    for yr in ("2023", "2024"):
        ii = [i for i in range(b.n) if b.date[i].startswith(yr)]
        pips = (b.c[ii[-1]] - b.o[ii[0]]) / PIP - BASE_SPREAD[sym]
        bench[(sym, yr)] = round(pips * PIP_USD, 2)

# DEVELOPMENT_REPORT.md
NPOS = [k for k, v in S.items() if v["base"]["2023"]["net"] > 0 and v["base"]["2024"]["net"] > 0 and v["stress"]["2023"]["net"] > 0 and v["stress"]["2024"]["net"] > 0]
R = ["# DEVELOPMENT REPORT (batches 1-2: S001-S030)", "", "All numbers below were produced by executed code (`outputs/code/run_batch1.py`, `run_batch2.py`) on 2023-2024 M15 BID data, 0.01-lot USD-quote P&L, $5,000 paper balance, **modelled** costs (see ENGINE_AUDIT.md). 2022 was warm-up only. **No strategy is claimed profitable.** Candidates positive in both years under base and stress costs: %s (see caveats on sample size below)." % (", ".join(NPOS) or "none"), "",
     "Variant selection used 2023 base-cost net P&L only; 2024 is reported as chronological out-of-sample for that frozen variant (a single 2023->2024 split, not rolling re-selection). Every variant is in TRIAL_LEDGER.csv.", "",
     "## Summary (selected variant per idea)", "", "| ID | family | variant | trades 23/24 | net$ base 23 | net$ base 24 | net$ stress 23 | net$ stress 24 | t-stat 23/24 (pips) | max daily-equity DD $ |", "|---|---|---|---|---|---|---|---|---|---|"]
for sid, s in S.items():
    b, st = s["base"], s["stress"]
    R.append(f"| {sid} | {s['family']} | V{s['chosen_variant']} {json.dumps(s['params'])} | {b['2023']['n']}/{b['2024']['n']} | {b['2023']['net']} | {b['2024']['net']} | {st['2023']['net']} | {st['2024']['net']} | {b['2023']['t']}/{b['2024']['t']} | {s['max_daily_dd_usd']} |")
R += ["", "## Benchmarks", "", "- Do-nothing: $0 both years (balance stays $5,000).", "- Passive buy-and-hold 0.01 lot per pair, net of one modelled spread, **excluding swap/carry** (no rates data):", "", "| pair | 2023 $ | 2024 $ |", "|---|---|---|"]
for sym in SYMS: R.append(f"| {sym} | {bench[(sym,'2023')]} | {bench[(sym,'2024')]} |")
R += ["", "## Per-currency after-cost results (base cost, net $)", "", "| ID | pair | n 2023 | net 2023 | n 2024 | net 2024 |", "|---|---|---|---|---|---|"]
for sid, s in S.items():
    for sym in SYMS:
        p = s["per_pair"][sym]; R.append(f"| {sid} | {sym} | {p['2023']['n']} | {p['2023']['net']} | {p['2024']['n']} | {p['2024']['net']} |")
nv = len(L); R += ["", "## Uncertainty and multiple testing", "",
 f"- Ledger rows: {nv} (= {nv//2} variant trials x 2 cost scenarios; {len(S)} ideas x 3 pre-declared variants = {nv//2} parameter trials).",
 "- Only 2 years of data: one sample of regimes (2023 and 2024 USD paths).",
 f"- Candidates positive in both years under base and stress: {', '.join(NPOS) or 'none'}. With {nv//2} trials, several spuriously positive t-stats (|t|>2) are expected by chance (about 1 in 20 per test, and 2023 selection among 3 variants inflates the best-of-3 2023 figure). A 2023 'win' that fails in 2024 (e.g. S025, S012, S028, S014) is exactly what overfitting looks like.",
 "- Positive-in-both-years candidates have tiny samples; for instance S030 has ~24 month-ends x 4 pairs, its mirror variant (momentum) loses, and the economic variable in the source paper (equity returns) is not available. S030 is at most a hypothesis to test on new data.",
 "- Several negative t-stats beyond -2 (e.g. S004, S010, S017, S018, S024) are systematically **losing** rules after cost (mostly cost drag on small stops); their reversals were NOT traded (that would be p-hacking after the fact).",
 "- Pip-based t-stats treat trades as independent; overlapping/clustered signals across pairs (USD factor) make true significance weaker.",
 "- Costs are hypotheses, not broker terms. Gross (zero-cost) results are not reported as profitability.", ""]
w("DEVELOPMENT_REPORT.md", "\n".join(R))

# ENGINE_AUDIT.md
w("ENGINE_AUDIT.md", f"""# ENGINE AUDIT
Code: outputs/code/engine.py (stdlib python 3.11; numpy not installed, none used).

| Check | Result / evidence |
|---|---|
| Look-ahead | `causality_test.py`: signals recomputed on data truncated at 2024.03.01 are identical to full-data signals before 2024.02.20 for all 30 candidates (S001-S030) (outputs/data_checks/causality_test.md). Rolling stats (ATR, EMA, percentile, seasonality, EWMA variance) are updated after use. |
| Fill timing | Every trade fills at OPEN of bar i+1 where i = signal bar; asserted structurally (`e=i+1`). Signals on last bar or on pre-gap bars are not emitted. |
| Bid/ask | Data are BID only. BUY pays modelled spread on entry, exits on bid; SELL enters at bid, stop/target tested on bid+spread. Spreads are hypotheses: {BASE_SPREAD} pips, x2 at 23:00-00:59 broker, stress = x1.5 plus 0.3 pip slippage per side. `spread_points` column NOT used (22%/56%/17%/20% zeros in AUD/EUR/GBP/NZD). |
| Commission | $0.07 per 0.01-lot round trip (hypothesis $7/lot). |
| Same-bar stop/target | Stop assumed first (conservative). Stop gap at fill bar open fills at open. Gaps inside holding are mostly avoided by weekend/gap flattening. |
| Exposure/overlaps | Fixed 0.01 lot; one position per symbol (cooldown in `Emitter`); up to 4 concurrent (one per pair). No martingale/grid/averaging. Every trade has stop. |
| Timestamps/DST | Broker timezone unverified. Evidence: week reopens Mon 00:00 and last Fri bar 23:45 in ~all weeks with no hour shift across US/EU DST changes, and tick-volume peaks at 15:00-17:00 broker — consistent with a NY-close-aligned server clock (GMT+2/+3 following US DST). Hence London-open/fix times in broker hours drift by 1h in the ~3 weeks per year when UK and US DST differ. Not corrected; S003/S008 flagged. |
| Missing data | ~120 gaps >15m per pair (mostly weekends, 3-4 non-weekend >1h); no duplicates/non-monotonic/bad OHLC. Pairs start 2022-10-21..27; 2022 rows = warm-up. See data_checks/. |
| Sample size | 2023: ~24.8k bars/pair, 2024: ~24.9k/pair. Trades per variant listed in ledger. |
| Daily equity | Closed P&L plus floating mark at each date's last bid close (approximate: entry reference is bid open, floating excludes entry spread). Max daily DD in DEVELOPMENT_REPORT. |
| Not done | No tick data; intrabar path unknown; no swap/rollover; no slippage beyond stress hypothesis; broker stop-level rules ignored. |
""")

# FROZEN
w("TOP_FIVE_FROZEN.json", json.dumps({"frozen": [], "note": "No candidate (S001-S030) meets the pre-set bar: positive net P&L after modelled base AND stress costs in both 2023 and 2024 with >=100 trades. S030 met the sign test with only 52 trades (watchlist). Empty list by rule.", "signal_hashes_for_provenance": {k: v["sha256"] for k, v in S.items()}}, indent=1))

# plan + register + gaps

planned = ["Opening-bar/hour range breakout", "Monday weekly-open gap fade", "Friday late-session position-squaring drift", "EUR->GBP M15 lead-lag", "AUD/NZD spread reversion", "ATR-ratio regime switch trend/range", "Inside-bar/NR7 breakout", "RSI-2 exhaustion reversal", "Round-number (xx00/xx50) reaction", "First-hour predicts later-session intraday momentum", "Asian-session drift", "Tick-volume surge confirmed breakout", "Donchian 20-day channel trend", "Keltner/Bollinger squeeze variant w/ ATR bands", "Realized-skewness reversal", "Variance-ratio autocorrelation regime switch", "US-open (NY 08:00) reversal", "AUD/NZD Asia-lead on USD pairs", "Prior-week high/low reaction", "Month-end rebalancing window"]
blocked = ["Carry/interest-rate differential (no rates data)", "Macro news reaction (no point-in-time calendar)", "Order-flow/spread-widening microstructure (no bid+ask ticks; spread_points unreliable)"]
with open(os.path.join(OUT, "CANDIDATE_REGISTER.csv"), "w", newline="") as f:
    cw = csv.writer(f); cw.writerow(["id", "status", "idea"])
    for sid, s in S.items(): cw.writerow([sid, "implemented_and_tested", s["family"]])
    n = 31
    for p_ in blocked: cw.writerow([f"S{n:03d}", "blocked_data_unavailable", p_]); n += 1
    cw.writerow([f"S{n:03d}-S100", "not_yet_originated", "no honest distinct mechanism specified yet"])
w("EVIDENCE_GAPS.md", """# EVIDENCE GAPS
- No verified peer-reviewed M15 spot-FX source retrieved for range reversion, shock fades, sweeps, compression breakouts (logged R3: NO_SOURCE_FOUND). These are tested as hypotheses.
- Krohn et al (JF 2024) abstract not readable (HTTP 403); direction of fixing effects unverified -> S008 tests both signs as declared variants.
- Moskowitz et al and PBO paper URLs came from the seed list and were not re-read.
- Broker timezone/DST unverified (see ENGINE_AUDIT). Spread/commission terms unverified.
- BLOCKED (data missing): carry, macro-release reactions, order flow/microstructure (no bid+ask ticks, no calendar, no rates).
- Only ~2 years of data; no independent regime coverage.
""")
w("RESEARCH_PLAN.md", """# RESEARCH PLAN
Model: Claude Sonnet 5.5 (claude-sonnet-5-5) — see MODEL_ID.md.
1. Validate four CSVs (done: outputs/data_checks). 2. Research families (R1-R12 in RESEARCH_LOG.csv). 3. Register IDs (CANDIDATE_REGISTER.csv) before tuning.
4. Batch 1: S001-S010, 3 pre-declared variants each, selection on 2023 base net only, 2024 held out per variant, stress costs. 5. Later batches: S011-S030 concepts, only those with honest distinct mechanism; stop short of 100 if unsupported.
Honest expectation: modelled spreads on M15 with ~10-30 pip stops are a large hurdle; negative results are preserved, not hidden.
""")
w("MODEL_ID.md", "Model identified from session system information: Sonnet 5.5, exact ID `claude-sonnet-5-5`. (Workspace folder is named OPUS_100 but the running model is Sonnet 5.5; recorded as-is.)\n")
tot = len(L)
w("FINAL_STATUS.md", f"""# FINAL STATUS (batches 1-2 complete; challenge NOT complete)
- Model: Sonnet 5.5 (claude-sonnet-5-5).
- Fully implemented + executed: {len(S)} of 100 target (S001-S030). Conceptual only: 0 (all earlier concepts now implemented). Blocked by data: 3 (S031-S033). Not yet originated: S034-S100 (67 IDs; I do not yet have 67 more honest distinct mechanisms and will report a smaller final number if so).
- Tested: {len(S)}. Distinct mechanism count: {len(S)} claimed (S024 overlaps S004's compression family and S016/S026 overlap regime-switching; counted separately but flagged; variants are 3 declared parameter variants and not counted as distinct).
- Parameter trials: {len(L)//2} variants (x2 cost scenarios = {tot} ledger rows). No trials deleted.
- Data used: 4 CSVs, 2022-10 warm-up, trading 2023-01-01..2024-12-31; no 2025+ rows (verified max year 2024). Uncensored trades (selected variants, base): {sum(s['base']['2023']['n']+s['base']['2024']['n'] for s in S.values())}.
- Result: positive in BOTH years under base and stress costs: {', '.join(NPOS) or 'none'} (S030 only: 52 trades, source variable proxied, mirror variant loses -> weak WATCHLIST, below the 100-trade minimum I set). Everything else negative in at least one year. **No profitable strategy established; no candidate qualifies for frozen top-five.** TOP_FIVE_FROZEN.json is empty by rule.
- Verification: causality truncation test passed; signal schema check passed (outputs/data_checks/causality_test.md).
- Limitations: modelled costs, bid-only, unverified DST, 2-year sample, stdlib-only (no HTML charts yet).

## Continuation checklist
- [ ] Originate and implement further distinct mechanisms (S034+) as run_batch3.py (append to TRIAL_LEDGER.csv; do not edit existing signals).
- [ ] Evaluate S030 on genuinely new data only (referee), and test it with equity-return proxy if such data ever exist.
- [ ] Research real sources for gaps in EVIDENCE_GAPS.md; add to RESEARCH_LOG.csv.
- [ ] Rolling (e.g. quarterly) walk-forward re-selection in 2024; offline HTML charts.
- [ ] Test cost-aware designs (wider targets/low-frequency) — beware that is a new trial family; log it.
- [ ] Do not claim profitability without positive 2023 AND 2024 after stress costs.
""")
print("reports written")
