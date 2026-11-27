"""Batch 8: currency-value power analysis, exactly as frozen in outputs/b8/VALUE_POWER_PREREGISTRATION.md
(refuses to run if the hash differs). Data give unconditional magnitudes only (FX volatility at each horizon,
cross-pair correlation, signal dispersion); effect sizes come from literature (MSSS 2017 draft; Rogoff 1996 half-lives).
No value signal is ever combined with a future FX return. Writes outputs/b8/value_power.json.
"""
import csv
import hashlib
import json
import math
import os
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all

B8 = os.path.join(ROOT, "outputs", "b8")
PREREG = os.path.join(B8, "VALUE_POWER_PREREGISTRATION.md")
SEAL = os.path.join(B8, "VALUE_POWER_SEAL_SHA256.txt")
PAIRS = OrderedDict([("AUDUSD", "AU"), ("EURUSD", "XM"), ("GBPUSD", "GB"), ("NZDUSD", "NZ")])
HORIZONS = (3, 6, 12, 24, 36)
B_MSSS = 0.027                 # quarterly slope per unit 5y log-RER change (MSSS Table 3, spec (i)); same units assumed
PRED_QUARTERS = 4              # unadjusted predictability horizon (MSSS local projections: ~1 year)
HALF_LIVES = (3.0, 5.0, 8.0)
PHIS = (1.0, 0.5)
T_BINDING = 2.82 + 0.84        # one-sided alpha 0.05/21 plus 80% power
T_BATCH = 2.5 + 0.84


def check_seal():
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    if h not in open(SEAL).read():
        raise SystemExit("preregistration hash mismatch; refusing to run")
    return h


def month_end_fx():
    """Month-end USD-per-foreign-unit: H.10 1999-01..2022-09, project bid candles 2022-10..2024-12."""
    fx = {p: {} for p in PAIRS}
    for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "FX_H10_DAILY.csv"))):
        for p in PAIRS:
            if r[p] not in ("", "ND"):
                fx[p][r["date"][:7]] = float(r[p])
    d = load_all()
    for p in PAIRS:
        for t, c in zip(d[p].ts, d[p].c):
            k = f"{t.year:04d}-{t.month:02d}"
            if k >= "2022-10":
                fx[p][k] = c
    return fx


def reer():
    out = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "external_data", "raw", "value", "bis_REER_broad_AU_XM_GB_NZ_US.csv"))):
        if r["TIME_PERIOD"] <= "2024-12":
            out.setdefault(r["REF_AREA"], {})[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return out


def rms(v):
    return math.sqrt(sum(x * x for x in v) / len(v))


def sd(v):
    m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def main():
    seal = check_seal()
    fx = month_end_fx(); re_ = reer()
    months = [f"{y:04d}-{m:02d}" for y in range(1999, 2025) for m in range(1, 13)]
    months = [m for m in months if all(m in fx[p] for p in PAIRS)]
    lr = {p: [math.log(fx[p][b] / fx[p][a]) for a, b in zip(months, months[1:])] for p in PAIRS}
    ps = list(PAIRS)
    rho = sum(corr(lr[a], lr[b]) for i, a in enumerate(ps) for b in ps[i + 1:]) / 6
    m_eff = 4 / (1 + 3 * rho)
    # horizon volatility (non-overlapping, per pair, log units)
    sig_h = {h: {p: rms([math.log(fx[p][months[k + h]] / fx[p][months[k]]) for k in range(0, len(months) - h, h)]) for p in PAIRS} for h in HORIZONS}
    # cross-sectionally demeaned quarterly returns (Model A noise)
    q_idx = list(range(0, len(months) - 3, 3))
    cs_noise = []
    for k in q_idx:
        r = [math.log(fx[p][months[k + 3]] / fx[p][months[k]]) for p in PAIRS]; mu = sum(r) / 4
        cs_noise += [x - mu for x in r]
    sig_cs_q = rms(cs_noise) * math.sqrt(4 / 3)          # undo the N/(N-1) shrinkage of demeaning
    # signal magnitudes from BIS REER (magnitude only; revised vintage)
    rel = {p: {m: math.log(re_[c][m] / re_["US"][m]) for m in re_[c] if m in re_["US"]} for p, c in PAIRS.items()}
    sig_months = [m for m in months if all(m in rel[p] and f"{int(m[:4]) - 5}{m[4:]}" in rel[p] for p in PAIRS)]
    x5 = {p: [rel[p][m] - rel[p][f"{int(m[:4]) - 5}{m[4:]}"] for m in sig_months] for p in PAIRS}
    cs_sd = [sd([x5[p][i] for p in PAIRS]) for i in range(len(sig_months))]
    sd_x_cs = sum(cs_sd) / len(cs_sd)
    dev_sd = {p: sd(list(rel[p][m] for m in months if m in rel[p])) for p in PAIRS}
    res = {"preregistration_sha256": seal, "months_fx": len(months), "first": months[0], "last": months[-1],
           "crosspair_corr_monthly": rho, "m_eff": m_eff, "sig_cs_quarterly": sig_cs_q, "signal_months": len(sig_months),
           "cs_sd_5y_rel_reer_change": sd_x_cs, "dev_sd_rel_reer": dev_sd, "thresholds": {"binding_t": T_BINDING, "batch_t": T_BATCH},
           "sig_h": sig_h, "model_A": {}, "model_B": {}}
    Tq = len(months) / 3
    for label, T_quarters, n_minus_1 in (("primary_1999_2024_4ccy", Tq, 3), ("hypothetical_1975_2024_3ccy_noEUR", 200, 2)):
        res["model_A"][label] = {}
        for h in HORIZONS:
            hq = h / 3
            t = B_MSSS * sd_x_cs * math.sqrt(T_quarters * n_minus_1) / sig_cs_q * min(hq, PRED_QUARTERS) / hq
            res["model_A"][label][h] = {"expected_t": t, "credible": t >= T_BINDING}
    for label, T_months, npairs in (("primary_1999_2024_4ccy", len(months), 4), ("hypothetical_1975_2024_3ccy_noEUR", 600, 3)):
        me = npairs / (1 + (npairs - 1) * rho)
        use = ps if npairs == 4 else [p for p in ps if p != "EURUSD"]
        res["model_B"][label] = {}
        for hl in HALF_LIVES:
            for phi in PHIS:
                row = {}
                for h in HORIZONS:
                    snr = sum(phi * (1 - 2 ** (-(h / 12) / hl)) * dev_sd[p] / sig_h[h][p] for p in use) / len(use)
                    t = snr * math.sqrt((T_months / h) * me)
                    row[h] = {"expected_t": t, "credible": t >= T_BINDING}
                res["model_B"][label][f"HL{hl:g}_phi{phi:g}"] = row
    anyA = any(v["credible"] for v in res["model_A"]["primary_1999_2024_4ccy"].values())
    anyB = any(v["credible"] for k, row in res["model_B"]["primary_1999_2024_4ccy"].items() if k.endswith("phi1") for v in row.values())
    res["any_credible_horizon_primary"] = bool(anyA or anyB)
    res["verdict_power"] = "CREDIBLE" if res["any_credible_horizon_primary"] else "INSUFFICIENT EVIDENCE"
    json.dump(res, open(os.path.join(B8, "value_power.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("sig_h",)}, indent=1))


if __name__ == "__main__":
    main()
