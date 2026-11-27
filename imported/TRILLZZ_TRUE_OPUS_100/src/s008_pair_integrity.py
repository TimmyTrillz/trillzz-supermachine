"""S008 pair-integrity audit (no P&L is computed here).

1. Regenerates S008's raw weekly signals from the frozen strategy module and PARAMS (code unchanged since batch 1).
2. Replays engine v1's `accept_non_overlapping` with logging, reproduces the frozen outputs/signals/S008.csv exactly, and
   records, for every dropped leg, the earlier S008 position that blocked it.
3. Writes the post-defect reconstruction (pre-registered in outputs/v8/V8_RISK_POLICY_PREREGISTRATION.md):
   PRIMARY R1 (causal, atomic non-overlap): weekly baskets in time order; a basket is skipped WHOLE if any of its
   symbols is still held AFTER the close of the new signal bar by an earlier accepted S008 basket (engine-v6 path
   exit bar index > new signal bar index; a position that exits at the close of the decision bar no longer exists
   when the new order fills at the next open). Otherwise BOTH legs are accepted. A basket with an unfillable leg is
   cancelled whole and holds nothing.
   SENSITIVITY R1-V1CMP: identical but with v1's own comparison (exit index >= signal index counts as held), which
   treats a same-bar exit as occupied. Reported, never selected.
Outputs: outputs/v8/S008_DROP_LOG.csv, outputs/v8/signals/S008R.csv (primary), outputs/v8/signals/S008R_V1CMP.csv,
outputs/v8/s008_integrity_numbers.json
"""
import csv
import hashlib
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.engine import BASE, simulate_one as v1_sim
from fxlab import engine_v4 as E4, engine_v6 as E6
from fxlab.strategies.common import Context
from fxlab.strategies import s008_xs_momentum as S8

OUT = os.path.join(ROOT, "outputs", "v8")


def main():
    os.makedirs(os.path.join(OUT, "signals"), exist_ok=True)
    ctx = Context(); prep = E4.PreparedV4(ctx.data)
    raw = S8.generate(ctx, S8.PARAMS)
    weeks = defaultdict(list)
    for g in raw:
        weeks[ctx.data[g.symbol].ts[g.i]].append(g)
    assert all(len(v) == 2 for v in weeks.values()), "raw generator always emits two legs"
    # --- v1 filter replay with logging (identical logic to fxlab.engine.accept_non_overlapping) ---
    busy = {}  # symbol -> (exit_i, week, side, reason)
    acc, log = [], []
    for g in sorted(raw, key=lambda s: (ctx.data[s.symbol].ts[s.i], s.symbol)):
        wk = ctx.data[g.symbol].ts[g.i]
        if g.symbol in busy and g.i <= busy[g.symbol][0]:
            bi, bwk, bside, breason = busy[g.symbol]
            log.append([wk.isoformat(), g.symbol, g.side, "DROPPED_BY_V1_PER_SYMBOL_OVERLAP_FILTER", bwk.isoformat(), bside, breason,
                        ctx.data[g.symbol].ts[bi].isoformat(), "same bar" if bi == g.i else ("later" if bi > g.i else "earlier")])
            continue
        t = v1_sim(ctx.data[g.symbol], g, BASE, "S008")
        if t is None:
            log.append([wk.isoformat(), g.symbol, g.side, "DROPPED_V1_UNSIMULATABLE", "", "", "", "", ""]); continue
        busy[g.symbol] = (t.exit_i, wk, g.side, t.reason)
        acc.append(g)
    frozen = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "signals", "S008.csv"))))
    rep = [(ctx.data[g.symbol].ts_str[g.i], g.symbol, g.side, str(g.stop_pips)) for g in acc]
    fz = [(r["signal_bar_open"], r["symbol"], r["side"], r["stop_pips"]) for r in frozen]
    reproduced = rep == fz
    fweeks = defaultdict(list)
    for r in frozen:
        fweeks[r["signal_bar_open"]].append(r)
    complete = sum(1 for v in fweeks.values() if len(v) == 2); incomplete = sum(1 for v in fweeks.values() if len(v) == 1)
    dropped_both = sum(1 for wk in weeks if wk.strftime("%Y.%m.%d %H:%M:%S") not in fweeks)
    reasons = defaultdict(int); timing = defaultdict(int); same_side = defaultdict(int)
    for row in log:
        reasons[row[6]] += 1; timing[row[8]] += 1
        same_side["blocked by same symbol, same side" if row[2] == row[5] else "blocked by same symbol, opposite side"] += 1
    with open(os.path.join(OUT, "S008_DROP_LOG.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week_signal_bar", "symbol", "side", "outcome", "blocking_position_week", "blocking_side", "blocking_v1_exit_reason",
                    "blocking_v1_exit_bar", "blocking_exit_vs_new_signal_bar"])
        w.writerows(log)
    # --- reconstructions using engine-v6 paths (no P&L recorded or printed) ---
    def reconstruct(v1cmp):
        hold = {}  # symbol -> exit_i or None (open to data end)
        recon, skipped, cancelled = [], [], []
        for wk in sorted(weeks):
            legs = weeks[wk]
            held = lambda g: g.symbol in hold and (hold[g.symbol] is None or (g.i <= hold[g.symbol] if v1cmp else g.i < hold[g.symbol]))
            if any(held(g) for g in legs):
                skipped.append(wk); continue
            paths = [E6.simulate_one(prep, g, BASE, "S008R") for g in legs]
            if any(r is None or r.status == "NOT_FILLED_DELAYED_ENTRY" for r in paths):
                cancelled.append(wk); continue
            for g, r in zip(legs, paths):
                hold[g.symbol] = r.exit_i if r.status == "CLOSED" else None
                recon.append(g)
        return recon, skipped, cancelled

    def write(name, sigs):
        rp = os.path.join(OUT, "signals", f"{name}.csv")
        with open(rp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["strategy_id", "symbol", "signal_bar_open", "side", "stop_pips", "target_pips", "max_hold_bars", "basket_id"])
            for g in sorted(sigs, key=lambda g: (ctx.data[g.symbol].ts[g.i], g.symbol)):
                w.writerow([name, g.symbol, ctx.data[g.symbol].ts_str[g.i], g.side, g.stop_pips, g.target_pips, g.max_hold,
                            ctx.data[g.symbol].ts[g.i].isoformat()])
        return hashlib.sha256(open(rp, "rb").read()).hexdigest()

    recon, skipped, cancelled = reconstruct(False)
    recon_b, skipped_b, cancelled_b = reconstruct(True)
    h1, h2 = write("S008R", recon), write("S008R_V1CMP", recon_b)
    nums = {"raw_weeks": len(weeks), "raw_signals": len(raw), "v1_accepted_signals": len(acc),
            "frozen_file_reproduced_exactly_from_raw_plus_v1_filter": reproduced, "frozen_groups": len(fweeks),
            "frozen_complete_two_leg": complete, "frozen_incomplete_one_leg": incomplete, "raw_weeks_with_both_legs_dropped": dropped_both,
            "dropped_legs": len(log), "dropped_by_blocking_exit_reason": dict(reasons), "blocking_exit_vs_new_bar": dict(timing),
            "dropped_by_side_relation": dict(same_side),
            "recon_R1_primary": {"baskets": len(recon) // 2, "signals": len(recon), "weeks_skipped_whole": len(skipped),
                                 "weeks_cancelled_unfillable": len(cancelled), "skipped_weeks": [w.isoformat() for w in skipped], "sha256": h1},
            "recon_R1_V1CMP_sensitivity": {"baskets": len(recon_b) // 2, "signals": len(recon_b), "weeks_skipped_whole": len(skipped_b),
                                           "weeks_cancelled_unfillable": len(cancelled_b), "sha256": h2}}
    json.dump(nums, open(os.path.join(OUT, "s008_integrity_numbers.json"), "w"), indent=1)
    print(json.dumps(nums, indent=1))


if __name__ == "__main__":
    main()
