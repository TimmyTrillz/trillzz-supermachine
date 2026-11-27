"""Audit pass 2: (a) gap-aware sensitivity re-simulation, (b) distinctness analysis, (c) funded-account feasibility.
Reads selected-variant signal files (outputs/signals) and the original trade logic; never modifies recorded results.
Outputs: data_checks/gap_sensitivity.csv, DISTINCTNESS_AUDIT.csv, DISTINCTNESS_PAIRS.csv, FUNDED_FEASIBILITY.csv, and
appends a gap-sensitivity section to BACKTEST_TEST_RESULTS.md. Run from workspace root."""
import csv, os, sys, json, math, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, load, simulate, stats, daily_equity, ROOT, PIP, PIP_USD, COMMISSION, BASE_SPREAD, spread_pips, SCEN
from audit_meta import CONF, CLUSTER
import strategies_batch1 as S1, strategies_batch2 as S2
OUT = os.path.join(ROOT, "outputs"); CANDS = {**S1.CANDS, **S2.CANDS}

def read_sig(path):
    return [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(path))]
SIG = {sid: read_sig(os.path.join(OUT, "signals", f"{sid}.csv")) for sid in CANDS}

# ---------------- (a) gap-aware engine (sensitivity only) ----------------
def simulate_gap_aware(rows, scen="base"):
    """Identical to engine.simulate except: on ANY bar, if the bar OPEN is beyond the stop the fill is at the open
    (adverse gap), and if the open is beyond the target the fill is at the open (favourable gap)."""
    trades = []; gap_stops = 0; gap_tgts = 0
    for (sid, sym, sig_t, side, stop, tgt, hold) in rows:
        b = load(sym); i = b.idx[sig_t]; e = i + 1
        sp = spread_pips(sym, b.hour[e], scen) * PIP; slip = SCEN[scen][1] * PIP
        if side == "BUY": entry = b.o[e] + sp + slip; stop_px, tgt_px = entry - stop * PIP, entry + tgt * PIP
        else: entry = b.o[e] - slip; stop_px, tgt_px = entry + stop * PIP, entry - tgt * PIP
        exit_px = None; j = e; last = min(e + hold - 1, b.n - 1)
        while True:
            spj = spread_pips(sym, b.hour[j], scen) * PIP
            if side == "BUY":
                o_, lo, hi = b.o[j], b.l[j], b.h[j]
                if o_ <= stop_px: exit_px = o_; gap_stops += (j > e)
                elif lo <= stop_px: exit_px = stop_px
                elif o_ >= tgt_px: exit_px = o_; gap_tgts += 1
                elif hi >= tgt_px: exit_px = tgt_px
            else:
                o_, lo, hi = b.o[j] + spj, b.l[j] + spj, b.h[j] + spj
                if o_ >= stop_px: exit_px = o_; gap_stops += (j > e)
                elif hi >= stop_px: exit_px = stop_px
                elif o_ <= tgt_px: exit_px = o_; gap_tgts += 1
                elif lo <= tgt_px: exit_px = tgt_px
            if exit_px is not None: break
            if j >= last or b.pre_gap[j]:
                exit_px = b.c[j] if side == "BUY" else b.c[j] + spj; break
            j += 1
        exit_px = exit_px - slip if side == "BUY" else exit_px + slip
        pips = ((exit_px - entry) if side == "BUY" else (entry - exit_px)) / PIP
        trades.append(dict(year=sig_t[:4], net=pips * PIP_USD - COMMISSION, pips=pips))
    return trades, gap_stops, gap_tgts

rows = []; lines = ["", "## Gap-aware sensitivity (all 30 selected variants, base costs; recorded results unchanged)", "",
                    "| ID | net 2023 recorded | net 2023 gap-aware | net 2024 recorded | net 2024 gap-aware | adverse stop-gaps (non-entry bars) | favourable target-gaps |", "|---|---|---|---|---|---|---|"]
changed_sign = []
for sid, sg in SIG.items():
    rec = simulate(sg, "base"); ga, gs, gt = simulate_gap_aware(sg, "base")
    r23 = stats([t for t in rec if t["year"] == "2023"])["net"]; r24 = stats([t for t in rec if t["year"] == "2024"])["net"]
    g23 = stats([t for t in ga if t["year"] == "2023"])["net"]; g24 = stats([t for t in ga if t["year"] == "2024"])["net"]
    rows.append([sid, r23, g23, r24, g24, gs, gt])
    lines.append(f"| {sid} | {r23} | {g23} | {r24} | {g24} | {gs} | {gt} |")
    if (r23 > 0) != (g23 > 0) or (r24 > 0) != (g24 > 0): changed_sign.append(sid)
with open(os.path.join(OUT, "data_checks", "gap_sensitivity.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["strategy_id", "net_2023_recorded", "net_2023_gap_aware", "net_2024_recorded", "net_2024_gap_aware", "adverse_gaps", "favourable_gaps"]); w.writerows(rows)
tot_adv = sum(r[5] for r in rows)
lines += ["", f"Total adverse non-entry-bar stop gaps across all selected variants: {tot_adv}. Strategies whose yearly P&L SIGN changes under gap-aware fills: {changed_sign or 'none'}. Gap-aware fills use bar opens only; true intrabar gaps/slippage in fast markets remain unmodelled.", ""]
open(os.path.join(OUT, "BACKTEST_TEST_RESULTS.md"), "a", encoding="utf-8").write("\n".join(lines))
print("gap done; total adverse gaps", tot_adv, "sign changes", changed_sign)

# ---------------- (b) distinctness ----------------
TR = {sid: simulate(sg, "base") for sid, sg in SIG.items()}
def daily_pnl(trs):
    d = {}
    for t in trs:
        k = load(t["sym"]).date[t["exit_i"]]; d[k] = d.get(k, 0.0) + t["net"]
    return d
DAYS = sorted({d for s in SYMS for d in load(s).date if "2023.01.01" <= d <= "2024.12.31"})
PN = {sid: [daily_pnl(t).get(d, 0.0) for d in DAYS] for sid, t in TR.items()}
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a); vb = sum((x - mb) ** 2 for x in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb) if va > 0 and vb > 0 else 0.0
def sigset(sid):
    return {(r[1], load(r[1]).idx[r[2]], r[3]) for r in SIG[sid]}
SS = {sid: sigset(sid) for sid in SIG}
def overlap(a, b, tol=2):
    sb = SS[b]; hit = 0
    for (s, i, side) in SS[a]:
        if any((s, i + d, side) in sb for d in range(-tol, tol + 1)): hit += 1
    return hit / max(1, len(SS[a]))
ids = sorted(SIG); pairs = []
for x in range(len(ids)):
    for y in range(x + 1, len(ids)):
        a, b = ids[x], ids[y]
        pairs.append((a, b, round(corr(PN[a], PN[b]), 3), round(overlap(a, b), 3), round(overlap(b, a), 3), CLUSTER[a] == CLUSTER[b]))
with open(os.path.join(OUT, "DISTINCTNESS_PAIRS.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["id_a", "id_b", "daily_pnl_corr_base", "pct_of_a_signals_matched_by_b_same_pair_side_within_2_bars", "pct_of_b_matched_by_a", "same_cluster"]); w.writerows(pairs)
# variant-to-variant similarity inside each strategy (regenerated variant signal files)
def var_overlap(sid):
    vs = []
    for vi in (1, 2, 3):
        p = os.path.join(OUT, "signals_variants", f"{sid}_V{vi}.csv"); sg = read_sig(p)
        vs.append({(r[1], load(r[1]).idx[r[2]], r[3]) for r in sg})
    vals = []
    for a in range(3):
        for b in range(a + 1, 3):
            inter = len(vs[a] & vs[b]); vals.append(inter / max(1, min(len(vs[a]), len(vs[b]))))
    return round(sum(vals) / len(vals), 3)
cat = {r["ID"]: r for r in csv.DictReader(open(os.path.join(OUT, "STRATEGY_CATALOG.csv")))}
dist_rows = []
for sid in ids:
    mine = [p for p in pairs if sid in (p[0], p[1])]
    best_c = max(mine, key=lambda p: abs(p[2])); other_c = best_c[1] if best_c[0] == sid else best_c[0]
    def ov(p): return p[3] if p[0] == sid else p[4]
    best_o = max(mine, key=ov); other_o = best_o[1] if best_o[0] == sid else best_o[0]
    vo = var_overlap(sid)
    cl = CLUSTER[sid]
    n_cl = sum(1 for k in CLUSTER.values() if k == cl)
    dup_flag = abs(best_c[2]) >= 0.5 or ov(best_o) >= 0.5
    verdict = ("DUPLICATE_RISK: treat as same discovery as " + (other_c if abs(best_c[2]) >= 0.5 else other_o)) if dup_flag else ("distinct_idea_but_shares_family_with_%d_others" % (n_cl - 1) if n_cl > 1 else "distinct_family")
    dist_rows.append([sid, cat[sid]["distinct_mechanism_family"], cl, n_cl, other_c, best_c[2], other_o, round(ov(best_o), 3), vo, "3 variants of one idea = ONE hypothesis, not 3 discoveries (mean signal overlap %.2f)" % vo, verdict])
with open(os.path.join(OUT, "DISTINCTNESS_AUDIT.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["strategy_id", "mechanism_family", "mechanism_cluster", "n_ideas_in_cluster", "most_pnl_correlated_with", "daily_pnl_corr", "highest_signal_overlap_with", "overlap_fraction", "mean_variant_signal_overlap", "variant_policy", "distinctness_verdict"]); w.writerows(dist_rows)
nclusters = len(set(CLUSTER.values())); ndup = sum(1 for r in dist_rows if str(r[-1]).startswith("DUPLICATE"))
print("clusters", nclusters, "dup-risk", ndup)
json.dump(dict(clusters=nclusters, dup_risk=ndup, max_abs_corr=max(abs(p[2]) for p in pairs), max_overlap=max(max(p[3], p[4]) for p in pairs)), open(os.path.join(OUT, "data_checks", "distinctness_summary.json"), "w"))

# ---------------- (c) funded-account feasibility (provisional rule set) ----------------
DAILY_LIM, MAX_LIM, BAL = 0.04 * 5000, 0.08 * 5000, 5000.0     # THIRD-PARTY-REPORTED Stellar Lite figures; NOT verified with FundedNext
fe = []
for sid, sg in SIG.items():
    tr = TR[sid]; eq, mdd, endbal = daily_equity(tr)
    vals = [e for _, e in eq]; prev = BAL; worst_day = 0.0
    for e in vals: worst_day = min(worst_day, e - prev); prev = e
    low = min([BAL] + vals)
    tgt_med = statistics.median(r[5] for r in sg); stop_med = statistics.median(r[4] for r in sg)
    costs = []
    for t in tr:
        b = load(t["sym"]); costs.append(spread_pips(t["sym"], b.hour[t["entry_i"]], "base") + COMMISSION / PIP_USD)
    c_med = statistics.median(costs)
    maxrisk = max(r[4] for r in sg) * PIP_USD
    months = 24.0; tpm = len(tr) / months
    n = len(tr); net = sum(t["net"] for t in tr)
    breach_d = worst_day <= -DAILY_LIM; breach_m = (BAL - low) >= MAX_LIM
    cost_ratio = c_med / tgt_med
    reasons = []
    if net <= 0: reasons.append("negative net P&L after modelled costs (no edge to execute)")
    if cost_ratio > 0.25: reasons.append("round-trip cost = %.0f%% of median target" % (100 * cost_ratio))
    if breach_m: reasons.append("equity drawdown %.0f would exceed provisional 8%% static max-loss ($400)" % (BAL - low))
    if breach_d: reasons.append("worst daily equity change would exceed provisional 4%% daily limit ($200)")
    if n < 100: reasons.append("only %d trades: too few to judge" % n)
    sm = {}
    for _f in ("batch1_summary.json", "batch2_summary.json"): sm.update(json.load(open(os.path.join(OUT, _f))))
    allpos = all(sm[sid][k][y]["net"] > 0 for k in ("base", "stress") for y in ("2023", "2024"))
    if not allpos: reasons.append("not positive in BOTH years under base AND stress costs")
    verdict = "INFEASIBLE_NO_VALIDATED_EDGE" if (not allpos or breach_m or breach_d) else "UNPROVEN_SMALL_SAMPLE" if n < 100 else "FEASIBLE_ON_RULES_ONLY"
    fe.append([sid, n, round(tpm, 1), round(net, 2), round(mdd, 2), round(worst_day, 2), round(BAL - low, 2), round(maxrisk, 2), round(100 * maxrisk / BAL, 3),
               stop_med, tgt_med, round(c_med, 2), round(100 * cost_ratio, 1), "yes" if breach_d else "no", "yes" if breach_m else "no", verdict, "; ".join(reasons)])
with open(os.path.join(OUT, "FUNDED_FEASIBILITY.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["strategy_id", "trades_2y", "trades_per_month", "net_usd_2y_base", "max_daily_equity_dd_usd", "worst_single_day_equity_change_usd", "max_drawdown_from_5000_usd",
                                    "max_single_trade_risk_usd_0.01lot", "max_single_trade_risk_pct", "median_stop_pips", "median_target_pips", "median_modelled_cost_pips_incl_commission", "cost_pct_of_target",
                                    "would_breach_4pct_daily", "would_breach_8pct_max", "feasibility", "reasons"])
    w.writerows(fe)
print("feasibility done", {r[15] for r in fe}, sum(1 for r in fe if r[14] == "yes"), "breach8")
