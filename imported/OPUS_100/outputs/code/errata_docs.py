"""Writes ERRATA_C14_EUDST_20261126.md from errata_20261126/errata_results.json and C14_RESCORE_ALL_SIGNALS.csv,
and APPENDS (never overwrites) notes to UPDATED_FINAL_STATUS.md, MODEL_ID.md and TRIAL_LEDGER.csv. Idempotent."""
import os, csv, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, "outputs"); D = os.path.join(OUT, "errata_20261126")
J = json.load(open(os.path.join(D, "errata_results.json")))
RS = list(csv.DictReader(open(os.path.join(D, "C14_RESCORE_ALL_SIGNALS.csv"))))
S = J["schedules"]; EV = J["event_studies"]; BE = J["break_even"]; ck = J["clock"]
def row(k):
    v = S[k]; b7, b14, s7, s14 = v["base_C07"], v["base_C14"], v["stress_C07"], v["stress_C14"]
    return f"| {k} | {v['n']} | {v['gross_pips']} | {b7['net_2023']} / {b7['net_2024']} = **{b7['total']}** | {b14['net_2023']} / {b14['net_2024']} = **{b14['total']}** | {s7['total']} | {s14['total']} | {b14['pf']} | {b14['max_dd']} |"
tot = {sc: (round(sum(float(r["C07_total"]) for r in RS if r["scenario"] == sc), 2), round(sum(float(r["C14_total"]) for r in RS if r["scenario"] == sc), 2)) for sc in ("base", "stress")}
M = f"""# ERRATA 2026-11-26: C14 commission and EU daylight-saving broker clock

Applied at the owner's request after the cross-session review (`CROSS_SESSION_REVIEW.md`). **No original result, signal file, ledger row or frozen document was modified**; everything here is a separately versioned correction in `outputs/errata_20261126/`, produced by `outputs/code/errata_c14_eudst.py` (engine v2, same spreads/slippage as before). Snapshot of all 225 files taken first: `snapshots/pre_errata_20261126/` + `.sha256`.

## E1. Broker clock: EU daylight-saving dates, not New York + 7h (independently verified here)
Test: mean tick volume and absolute move of the 14:30 and 15:30 broker bars on weekdays, split by US/EU mismatch days (US on summer time, EU not; 35 weekdays in 2023-24) versus all other weekdays. The US 08:30 ET data releases fall at broker 15:30 under both hypotheses outside mismatch weeks, but at **14:30 under the EU-DST clock** and 15:30 under NY + 7h during mismatch weeks.

| Pair | mismatch 14:30 vol / pips | mismatch 15:30 vol / pips | normal 14:30 vol / pips | normal 15:30 vol / pips |
|---|---|---|---|---|
""" + "\n".join(f"| {s} | {c['mm_1430']['mean_tickvol']} / {c['mm_1430']['mean_abs_pips']} | {c['mm_1530']['mean_tickvol']} / {c['mm_1530']['mean_abs_pips']} | {c['nm_1430']['mean_tickvol']} / {c['nm_1430']['mean_abs_pips']} | {c['nm_1530']['mean_tickvol']} / {c['nm_1530']['mean_abs_pips']} |" for s, c in ck.items()) + f"""

The spike sits at 14:30 in mismatch weeks on {J['mm_votes']}/4 pairs and at 15:30 otherwise on {J['nm_votes']}/4: the data's clock is **UTC+2 in winter / UTC+3 on EU summer-time dates**, as the TRUE OPUS project found from FOMC and payroll timing. My earlier assumption (broker = New York + 7h) was wrong in those weeks. The tick-volume test in `S034_FINAL_ROBUSTNESS.md` section 2 excluded mismatch weeks, so it **could not** distinguish the two hypotheses; its statement that it "supports a NY-aligned clock" is withdrawn.

Consequences:
- London 07:00 and 16:00 are broker 09:00 and 18:00 **all year**; New York 08:00 and 16:00 are broker 15:00 and 23:00 except in mismatch weeks, when they are **14:00 and 22:00**.
- S034's "timezone-aware" schedule T3 (10:00 start in mismatch weeks) was mis-specified. The correct schedule keeps 09:00 and ends at 14:00 in mismatch weeks.
- S040's mismatch-week trades should have started at 18:00 (not 19:00) and ended at 22:00 (not 23:00).
- Strategies S001-S030 were specified directly in broker hours, so their results do not change. Only the session descriptions attached to them (e.g. S008 "London fix", S003 "London open") are an hour off in mismatch weeks.

## E2. Commission: C14 ($0.14 per 0.01-lot round trip) shown beside the recorded C07 ($0.07)
FundedNext's official page says "$7 … per side" without naming the lot unit; under the standard per-lot reading a 0.01-lot round trip costs $0.14. The lot basis remains unconfirmed (no FundedNext account exists), so both are kept.
- Sum over all {len(RS)//2} selected signal files: base C07 ${tot['base'][0]} → C14 ${tot['base'][1]}; stress C07 ${tot['stress'][0]} → C14 ${tot['stress'][1]}. Full table: `errata_20261126/C14_RESCORE_ALL_SIGNALS.csv`.
- Positive in both years under base AND stress at C14: **{', '.join(J['c14_positive_both_years_base_and_stress']) or 'none'}** (S030: 52 trades, an unvalidated proxy; still watchlist only).

## E3. S034 and S040 under both corrections (engine v2; gross = zero-cost pips/trade; net USD at 0.01 lot)
{J['changed_signals']['S034']} of {J['changed_signals']['S034_n'][0]} S034 signals and {J['changed_signals']['S040']} of {J['changed_signals']['S040_n'][0]} S040 signals change (exactly the mismatch-week days).

| Version | n | gross pips | base C07: 2023 / 2024 = total | base C14: 2023 / 2024 = total | stress C07 total | stress C14 total | PF (base C14) | max DD $ (base C14) |
|---|---|---|---|---|---|---|---|---|
{row('S034_recorded')}
{row('S034_EU_clock')}
{row('S040_recorded')}
{row('S040_EU_clock')}

Event studies re-run with the corrected clock (gross pips, same 10-day block bootstrap):

| Leg | n | mean | 2023 | 2024 | 95% CI | break-even C07 / C14 |
|---|---|---|---|---|---|---|
| S034 leg A EURUSD SELL | {EV['S034_legA_EURUSD']['n']} | {EV['S034_legA_EURUSD']['mean']} | {EV['S034_legA_EURUSD']['y2023']} | {EV['S034_legA_EURUSD']['y2024']} | {EV['S034_legA_EURUSD']['ci95']} | {round(BE['EURUSD']['C07'], 2)} / {round(BE['EURUSD']['C14'], 2)} |
| S040 GBPUSD BUY | {EV['S040_GBPUSD']['n']} | {EV['S040_GBPUSD']['mean']} | {EV['S040_GBPUSD']['y2023']} | {EV['S040_GBPUSD']['y2024']} | {EV['S040_GBPUSD']['ci95']} | {round(BE['GBPUSD']['C07'], 2)} / {round(BE['GBPUSD']['C14'], 2)} |
| S040 EURUSD BUY | {EV['S040_EURUSD']['n']} | {EV['S040_EURUSD']['mean']} | {EV['S040_EURUSD']['y2023']} | {EV['S040_EURUSD']['y2024']} | {EV['S040_EURUSD']['ci95']} | {round(BE['EURUSD']['C07'], 2)} / {round(BE['EURUSD']['C14'], 2)} |

Reading:
- The corrected clock nudges both gross means up slightly: S034 from 1.56 to 1.67 pips/trade and S040 from 1.87 to 2.06. This is a bug fix, not a selected variant, and the totals move by only ~$6-10.
- **At C14 every version loses money at base cost, and every version loses under stress at either commission.**
- Under C14 both event-study means fall below break-even (EURUSD 2.1, GBPUSD 2.4 pips). S040 GBPUSD's 2024 mean is only 0.16 pip.
- **Verdicts unchanged: S034 REJECTED (frozen); S040 FAILS the economic bar.** No new configuration is promoted, and none will be tuned from these numbers.

## E4. Other corrections recorded
- **Model:** phases 1-5 of this workspace ran on Sonnet 5.5 (`claude-sonnet-5-5`); from 2026-11-26 the session runs on **Opus 5.5** (`claude-opus-5-5`). Appended to MODEL_ID.md.
- **Account context** (from the owner's other projects, not verified here): the owner's real account is a **£5,000 GBP MetaQuotes-Demo**; no FundedNext account has been bought. The owner's internal P0 policy ($1,000 notional, $12.50 per trade, $25 aggregate, $50 daily, $150 overall) admits only one AUDUSD or NZDUSD 0.01 position, so EURUSD/GBPUSD strategies such as S034 and S040 are not executable under P0 at all. This workspace's `FUNDED_FEASIBILITY.csv` used provisional third-party FundedNext limits and stays labelled provisional.
- **Isolation:** this workspace read other sessions' transcripts on 2026-11-26 at the owner's request (see CROSS_SESSION_REVIEW.md); later work is not independent of them.
"""
open(os.path.join(OUT, "ERRATA_C14_EUDST_20261126.md"), "w", encoding="utf-8").write(M)

TAG = "<!-- errata_20261126 -->"
def append_once(path, text):
    cur = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if TAG in cur: return False
    open(path, "a", encoding="utf-8").write("\n\n" + TAG + "\n" + text)
    return True
append_once(os.path.join(OUT, "UPDATED_FINAL_STATUS.md"), f"""## Errata 2026-11-26 (appended; text above unchanged)
See `ERRATA_C14_EUDST_20261126.md` and `CROSS_SESSION_REVIEW.md`.
- Broker clock verified here as UTC+2/+3 on **EU** daylight-saving dates (not New York + 7h): affects only the 35 US/EU mismatch weekdays.
- At C14 commission ($0.14/round trip) S034 is base **${S['S034_recorded']['base_C14']['total']}** (corrected clock ${S['S034_EU_clock']['base_C14']['total']}) and S040 base **${S['S040_recorded']['base_C14']['total']}** (corrected clock ${S['S040_EU_clock']['base_C14']['total']}); all stress results negative.
- Only S030 stays positive in both years under base and stress at C14 (52 trades; watchlist only).
- Verdicts unchanged: 0 validated strategies; TOP_FIVE_FROZEN.json stays empty.
- Model from 2026-11-26: Opus 5.5 (`claude-opus-5-5`); earlier phases Sonnet 5.5.
""")
append_once(os.path.join(OUT, "MODEL_ID.md"), "2026-11-26: the session now runs on **Opus 5.5** (`claude-opus-5-5`, from session system information). All work before this date (batches 1-2, quality gate, next phase, S034 final, S040-S043) was produced by Sonnet 5.5 (`claude-sonnet-5-5`). Outputs from 2026-11-26 on (CROSS_SESSION_REVIEW.md, errata) are Opus 5.5.\n")
# ledger: append correction trials (corrected-clock re-implementations), never edit existing rows
LED = os.path.join(OUT, "TRIAL_LEDGER.csv"); cols = next(csv.reader(open(LED))); have = {r["trial_id"] for r in csv.DictReader(open(LED))}
with open(LED, "a", newline="") as fh:
    w = csv.DictWriter(fh, cols)
    for sid, key, pair in (("S034", "S034_EU_clock", "EURUSD"), ("S040", "S040_EU_clock", "GBPUSD")):
        for sc in ("base", "stress"):
            for cn in ("C07", "C14"):
                tid = f"{sid}-V1c-{sc}-{cn}-engine_v2-EUclock"
                if tid in have: continue
                v = S[key][f"{sc}_{cn}"]
                w.writerow(dict(trial_id=tid, strategy_id=sid, variant="1c", params=json.dumps(dict(correction="EU-DST broker clock; mismatch-week schedule fixed", commission_per_rt=0.07 if cn == "C07" else 0.14)),
                                scenario=sc, signals=S[key]["n"], n_2023="", net_2023=v["net_2023"], exp_pips_2023="", t_2023="", n_2024="", net_2024=v["net_2024"], exp_pips_2024="", t_2024="",
                                net_total=v["total"], pf_total=v["pf"], net_by_pair=json.dumps({pair: v["total"]}), role="errata_correction_not_a_new_trial",
                                decision_reason="clock/commission correction 2026-11-26; verdict unchanged (S034 rejected, S040 fails economic bar)"))
print("errata written; ledger rows", sum(1 for _ in open(LED)) - 1)
