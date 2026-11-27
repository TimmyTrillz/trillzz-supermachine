"""Gate CVM (sealed outputs/premia_gate/CVM_GATE_PREREGISTRATION.md). Unconditional quantities only: no signal is ever
combined with a future return. Reads 2010-2024 M15 bars and the 2026-11-26 spec export. Writes outputs/premia_gate/cvm_gate.json."""
import os, sys, csv, json, math, glob, hashlib
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); G = os.path.join(ROOT, "outputs", "premia_gate")
pre = os.path.join(G, "CVM_GATE_PREREGISTRATION.md")
assert hashlib.sha256(open(pre, "rb").read()).hexdigest() in open(os.path.join(G, "CVM_GATE_SEAL_SHA256.txt")).read(), "seal mismatch"
sys.path.insert(0, HERE); import risk_policy as RP
ACC, P0 = RP.get_policy("ACCOUNT_C"), RP.get_policy("P0")
DD = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
PAIRS = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "EURGBP"]
SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5, "EURGBP": 1.5}
SLIP_RT = 0.6; C14 = 0.14; ROLL_PER_MONTH = 30.4
pip = lambda s: 0.01 if s.endswith("JPY") else 0.0001

# ---------- monthly bars (open of first bar, high, low, close of last bar) ----------
def monthly(sym):
    out = {}
    for y in range(2010, 2025):
        with open(os.path.join(DD, f"{sym}_M15_{y}.csv")) as fh:
            next(fh)
            for line in fh:
                a = line.split(","); m = a[0][:7]; o, h, l, c = float(a[1]), float(a[2]), float(a[3]), float(a[4])
                if m not in out: out[m] = [o, h, l, c]
                else:
                    r = out[m]; r[1] = max(r[1], h); r[2] = min(r[2], l); r[3] = c
    return out
MB = {s: monthly(s) for s in PAIRS}
months = sorted(m for m in MB["EURUSD"] if "2011.01" <= m <= "2024.12")
assert len(months) == 168 and all(m <= "2024.12" for s in PAIRS for m in MB[s])
prev = lambda m: (f"{int(m[:4]) - 1}.12" if m[5:] == "01" else f"{m[:4]}.{int(m[5:]) - 1:02d}")
gbp_close = {m: MB["GBPUSD"][m][3] for m in MB["GBPUSD"]}
def pipval(s, m):
    px = MB[s][m][3]
    if s == "EURGBP": return 0.10 * gbp_close[m]
    if s.startswith("USD"): return 1000 * pip(s) / px
    return 0.10

# ---------- spec export: swaps, contract sizes, currencies ----------
specf = glob.glob(os.path.join(ROOT, "DATA_EXT", "mt5_spec_20261126", "TRILLZZ_OPUS100_spec_all_*.csv"))[0]
SP = {}
for r in csv.DictReader(open(specf, encoding="latin-1")):
    if r["symbol"] != "*" and r["field"] != "listed": SP.setdefault(r["symbol"], {"path": r["path"]})[r["field"]] = r["value"]
fx = {s: v for s, v in SP.items() if v["path"].startswith("Forex")}
ccys = sorted({v.get("base_currency") for v in fx.values()} | {v.get("profit_currency") for v in fx.values()})
idx = {s: v for s, v in SP.items() if v["path"].startswith("Index")}; met = {s: v for s, v in SP.items() if v["path"].startswith("Metal")}

# ---------- per-pair quantities ----------
rets = {s: [math.log(MB[s][m][3] / MB[s][prev(m)][3]) for m in months] for s in PAIRS}
P = {}
for s in PAIRS:
    r = rets[s]; avgpx = sum(MB[s][m][3] for m in months) / len(months)
    rms = math.sqrt(sum(x * x for x in r) / len(r)); rms_pips = rms * avgpx / pip(s)
    pv = sum(pipval(s, m) for m in months) / len(months)
    L, S = float(SP[s]["swap_long"]) / 10, float(SP[s]["swap_short"]) / 10      # points -> pips per rollover
    swap_a = ROLL_PER_MONTH * (max(0, -L) + max(0, -S)) / 2; swap_b = ROLL_PER_MONTH * (-(L + S) / 2)
    cost_a = SPREAD[s] + SLIP_RT + C14 / pv + swap_a; cost_b = SPREAD[s] + SLIP_RT + C14 / pv + swap_b
    last = MB[s]["2024.12"][3]
    notional = 1000.0 if s.startswith("USD") else (1000 * last * gbp_close["2024.12"] if s == "EURGBP" else 1000 * last)
    feas = {}
    for name, risk in (("ACCOUNT_C", ACC["per_trade"]), ("P0", P0["per_trade"]), ("6pos_25", 25.0), ("5pos_30", 30.0)):
        hits = []; nat_over = 0; nat_n = 0
        for k, m in enumerate(months):
            o, h, l, c = MB[s][m]; pvm = pipval(s, m); stop = (risk - cost_a * pvm) / pvm
            if stop <= 0: hits.append(1.0); continue
            up, dn = (h - o) / pip(s), (o - l) / pip(s)
            hits.append(((1.0 if dn >= stop else 0.0) + (1.0 if up + SPREAD[s] >= stop else 0.0)) / 2)
            if k >= 12:
                trail = math.sqrt(sum(x * x for x in r[k - 12:k]) / 12) * MB[s][prev(m)][3] / pip(s)
                nat_n += 1; nat_over += 1 if (2 * trail + cost_a) * pvm > risk else 0
        feas[name] = dict(stop_pips=round((risk - cost_a * pv) / pv, 1), p_stop_touch_month=round(sum(hits) / len(hits), 3),
                          share_natural_2rms_stop_over_cap=round(nat_over / nat_n, 3))
    P[s] = dict(rms_monthly_pct=round(100 * rms, 2), rms_pips=round(rms_pips, 1), rms_usd=round(rms_pips * pv, 2), pipval_usd=round(pv, 4),
                swap_long_pips=L, swap_short_pips=S, swap_month_view_a=round(swap_a, 1), swap_month_markup_b=round(swap_b, 1),
                cost_pips_a=round(cost_a, 2), cost_pips_b=round(cost_b, 2), cost_over_rms_a=round(cost_a / rms_pips, 4),
                notional_usd_end2024=round(notional, 0), fits_notional_ACCOUNT_C=notional <= ACC["notional_cap"], fits_notional_P0=notional <= P0["notional_cap"], feas=feas)

# ---------- breadth ----------
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b)); den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den
C = [[corr(rets[a], rets[b]) for b in PAIRS] for a in PAIRS]
n = len(PAIRS); m_eff = n * n / sum(C[i][j] ** 2 for i in range(n) for j in range(n))
avg_abs_rho = sum(abs(C[i][j]) for i in range(n) for j in range(n) if i != j) / (n * (n - 1))

def zup(p):
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * math.erfc(mid / math.sqrt(2)) > p: lo = mid
        else: hi = mid
    return (lo + hi) / 2
M = 99; K = zup(0.05 / M) + 0.8416; K_owner = zup(0.01 / M) + 0.8416
c_med = sorted(P[s]["cost_over_rms_a"] for s in PAIRS)[n // 2]
S_LIT = {"0.6": 0.6 / math.sqrt(12), "0.4": 0.4 / math.sqrt(12)}

def power(breadth):
    neff = 168 * breadth; s_req = K / math.sqrt(neff)
    yrs = {k: (round((K / (v - c_med)) ** 2 / breadth / 12, 1) if v > c_med else None) for k, v in S_LIT.items()}
    return dict(breadth=round(breadth, 2), N_eff=round(neff), S_req=round(s_req, 4), S_req_owner_K=round(K_owner / math.sqrt(neff), 4), years_needed=yrs)
PW = {"ACCOUNT_C_3pos": power(min(m_eff, 3)), "6pos_variant": power(min(m_eff, 6))}

# ---------- economics at the assumed Sharpe (no signals) ----------
def econ(npos, sharpe_a):
    s_m = sharpe_a / math.sqrt(12)
    per = [s_m * P[s]["rms_usd"] - P[s]["cost_pips_a"] * P[s]["pipval_usd"] for s in PAIRS]
    mean_per = sum(per) / len(per); sig = sum(P[s]["rms_usd"] for s in PAIRS) / n
    vol_y = sig * math.sqrt(npos + npos * (npos - 1) * avg_abs_rho) * math.sqrt(12)
    return dict(expected_usd_per_year=round(12 * npos * mean_per, 1), book_vol_usd_per_year=round(vol_y, 1))
EC = {f"{npos}pos_S{sa}": econ(npos, float(sa)) for npos in (3, 6) for sa in ("0.4", "0.6")}

pairs_fit = [s for s in PAIRS if P[s]["fits_notional_ACCOUNT_C"] and P[s]["feas"]["ACCOUNT_C"]["stop_pips"] > 0]
med_hit = sorted(P[s]["feas"]["ACCOUNT_C"]["p_stop_touch_month"] for s in PAIRS)[n // 2]
P1 = PW["ACCOUNT_C_3pos"]["S_req"] + c_med <= 0.15
P2 = S_LIT["0.6"] >= PW["ACCOUNT_C_3pos"]["S_req"] + c_med
P3 = len(pairs_fit) >= 3 and med_hit <= 0.25
OUT = dict(seal=open(os.path.join(G, "CVM_GATE_SEAL_SHA256.txt")).read().split()[0], account_policy_seal=RP.verify_seal(), months=len(months),
           pairs=P, m_eff=round(m_eff, 2), avg_abs_corr=round(avg_abs_rho, 3), corr={a: {b: round(C[i][j], 2) for j, b in enumerate(PAIRS)} for i, a in enumerate(PAIRS)},
           K=round(K, 3), K_owner=round(K_owner, 3), median_cost_over_rms=c_med, literature_per_trade_sharpe=S_LIT, power=PW, economics=EC,
           demo_universe=dict(fx_symbols=len(fx), distinct_currencies=len(ccys), currencies=ccys, index_cfds={s: v.get("contract_size") for s, v in idx.items()},
                              metals={s: v.get("contract_size") for s, v in met.items()}),
           decision=dict(P1=P1, P2=P2, P3=P3, pairs_fit=pairs_fit, median_p_stop=med_hit, verdict="PASS" if (P1 and P2 and P3) else "FAIL"))
json.dump(OUT, open(os.path.join(G, "cvm_gate.json"), "w"), indent=1)
for s in PAIRS:
    p = P[s]; print(s, p["rms_pips"], "pips", "$", p["rms_usd"], "| swapL/S", p["swap_long_pips"], p["swap_short_pips"], "| cost a/b", p["cost_pips_a"], p["cost_pips_b"],
                    "| c/RMS", p["cost_over_rms_a"], "| notional", p["notional_usd_end2024"], "| stop/P(hit) C:", p["feas"]["ACCOUNT_C"], "P0:", p["feas"]["P0"]["p_stop_touch_month"])
print("m_eff", OUT["m_eff"], "avg|rho|", OUT["avg_abs_corr"], "K", OUT["K"], "Kown", OUT["K_owner"], "c_med", c_med)
print(json.dumps(PW)); print(json.dumps(EC)); print(OUT["demo_universe"]["distinct_currencies"], OUT["demo_universe"]["currencies"]); print(OUT["decision"])
