"""DESCRIPTIVE (no new trial, no verdict change): continuous account replay of the sealed CVM signals under ACCOUNT_C v5
(challenge reading: realised losses not counted) at $5k, to get $/year and worst drawdown; larger sizes scale linearly because
every v5 limit is a share of the balance and CVM lots = floor(size/5000) x 0.01 (the sealed stop makes risk exactly 0.8% at 0.01 per $5k)."""
import os, sys, json
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "cvm_scorecard.py"), encoding="utf-8").read().split("OUT = {}")[0]
g = {"__file__": os.path.join(HERE, "cvm_scorecard.py"), "__name__": "sc"}; exec(compile(src, "sc", "exec"), g)
PX, CAL, MEND_CAL, SEL, RP, mi, PAIR, SPREAD, RATE, pipsz, pos_value = (g[k] for k in ("PX","CAL","MEND_CAL","SEL","RP","mi","PAIR","SPREAD","RATE","pipsz","pos_value"))
POL5 = RP.get_policy("ACCOUNT_C_V5", 5000.0, "USD")

def continuous(k0, k1):
    realised = 0.0; pos = {}; prev = 5000.0; eq_m = []; peak = 5000.0; mdd = 0.0; halted = False
    def equity(i): return 5000.0 + realised + sum(pos_value(p, i) for p in pos.values())
    def close(c, i):
        nonlocal realised; realised += pos_value(pos.pop(c), i)
    for k in range(k0, k1 + 1):
        if k not in MEND_CAL: continue
        i = MEND_CAL[k]; sel = dict(SEL.get(k, []))
        for c in list(pos):
            if c not in sel or sel[c] != pos[c]["dir"]: close(c, i)
        eq_m.append((k, equity(i)))
        if halted or k > mi(2024, 11): continue
        for c, d in SEL.get(k, []):
            if c in pos or PX[c][i][0] is None: continue
            pair = PAIR[c]; P0 = PX[c][i][0]; pip = pipsz(pair); pv = 0.10 if pair.endswith("USD") else 1000 * pip / P0
            cost = SPREAD[pair] + 0.6 + 0.14 / pv; stop = POL5["per_trade_max"] / pv - cost; nt = 1000 * P0 if pair.endswith("USD") else 1000.0
            eq = equity(i)
            st = dict(equity=eq, day_pnl=eq - prev, n_open_plus_pending=len(pos), open_stop_risk=sum(p["risk"] for p in pos.values()), pending_stop_risk=0.0,
                      floating_loss=sum(max(0.0, -pos_value(p, i)) for p in pos.values()), realised_loss_cycle=0.0, open_pending_notional=sum(p["notional"] for p in pos.values()),
                      realised_phase_profit=0.0, phase_target=1e12, trading_days_done=0)
            lots, why = RP.check_entry_v5(POL5, st, stop, cost, pv, nt, slow=True, funded=False)
            if not lots: continue
            ri, ru = RATE[c].get(k), RATE["USD"].get(k); pdir = d if pair.endswith("USD") else -d
            pos[c] = dict(c=c, dir=d, P0=P0, i0=i, stop=P0 - pdir * stop * pip, pdir=pdir, cost=cost * pv, notional=nt,
                          gap=(ri - ru) / 100.0 if (ri is not None and ru is not None) else 0.0, risk=(stop + cost) * pv)
        prev = equity(i); i_next = MEND_CAL.get(k + 1, len(CAL) - 1)
        for j in range(i + 1, i_next + 1):
            for c in list(pos):
                P, has = PX[c][j]
                if has and ((pos[c]["pdir"] > 0 and P <= pos[c]["stop"]) or (pos[c]["pdir"] < 0 and P >= pos[c]["stop"])): close(c, j)
            eq = equity(j); peak = max(peak, eq); mdd = max(mdd, peak - eq)
            if 5000.0 - eq >= 300.0 and not halted:
                for c in list(pos): close(c, j)
                halted = True
            elif eq - prev <= -100.0:
                for c in list(pos): close(c, j)
            prev = eq
    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]
    return dict(years=round(yrs, 1), profit_usd=round(end - 5000.0, 2), per_year_usd=round((end - 5000.0) / yrs, 2), per_year_pct=round(100 * (end - 5000.0) / yrs / 5000.0, 2),
                worst_drawdown_usd=round(mdd, 2), worst_drawdown_pct=round(100 * mdd / 5000.0, 2), halted_by_own_6pct=halted)

R = {p: continuous(mi(a, 1), mi(b, 12)) for p, (a, b) in {"1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items()}
SC = json.load(open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "outputs", "cvm_long", "cvm_scorecard.json")))
OUT = {"base_5k_continuous_v5": R, "pass_odds_v5_challenge": {k: v for k, v in SC.items() if k.endswith("v5_challenge")}, "sizes": {}}
for A in (5000, 10000, 25000, 50000):
    m = A // 5000
    OUT["sizes"][A] = dict(cvm_lots=round(0.01 * m, 2), ea_allowed=A < 50000,
                           per_year_usd={p: round(v["per_year_usd"] * m, 0) for p, v in R.items()},
                           worst_drawdown_usd={p: round(v["worst_drawdown_usd"] * m, 0) for p, v in R.items()},
                           pass_odds="identical to $5k in % terms (all limits scale)")
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "outputs", "cvm_long", "account_size_scenarios.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
