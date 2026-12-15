"""v16 discovery preflight. Uses ONLY unsigned magnitudes from authorised on-disk data (H.10 daily 1999-2017; the
2018-2022 part is not read) plus the v14 registry.  No signed returns, no event outcomes."""
import json, math, csv
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; WS = HERE.parents[1]
RAW = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/external_data/raw')
REG = pd.read_csv(WS / 'trillzz_reconciliation_v14/registry/mechanism_registry.csv')
Z = 3.0 + 0.84

def h10():
    out = {}
    for s in ('DEXUSAL', 'DEXUSEU', 'DEXUSNZ', 'DEXUSUK'):
        d = pd.read_csv(RAW / f'fred_{s}' / f'{s}.csv', parse_dates=['observation_date']); d[s] = pd.to_numeric(d[s], errors='coerce')
        out[s] = d.dropna().set_index('observation_date')[s]
    df = pd.DataFrame(out)
    return df[(df.index >= '1999-01-01') & (df.index <= '2017-12-31')]          # reserved 2018-2022 never loaded past here

def k2_power():
    df = h10(); r4 = np.log(df).diff(4).iloc[4::4]                                # non-overlapping 4-business-day returns (unsigned use only)
    aud_pips = (df.DEXUSAL.diff(4).iloc[4::4] / 1e-4)
    rms_aud = float(np.sqrt((aud_pips ** 2).mean())); rms_basket_pct = float(np.sqrt((r4.mean(axis=1) ** 2).mean()) * 100)
    n_meetings = 8 * 19                                                           # scheduled FOMC meetings 1999-2017 (8 per year)
    out = {}
    for share in (1.0, 0.5):                                                      # all meetings, or only |dy| >= 5bp (assumed ~half)
        n = int(n_meetings * share)
        out[f'n={n}'] = dict(mde_aud_pips=round(Z * rms_aud / math.sqrt(n), 1), mde_basket_pct=round(Z * rms_basket_pct / math.sqrt(n), 3))
    # plausible delayed effect: Fed IFDP 2017: 2.5-5% dollar move per 100bp; typical FOMC-day 2y move 5-10bp => 0.125-0.5% total;
    # assume at most half arrives with delay => 0.06-0.25% => at AUD ~0.75: ~5-19 pips
    return dict(rms_4day_aud_pips=round(rms_aud, 1), rms_4day_basket_pct=round(rms_basket_pct, 3), mde=out,
                plausible_delayed_move_aud_pips=[5, 19], plausible_delayed_move_basket_pct=[0.06, 0.25],
                note='MDE uses RMS of unconditional non-overlapping 4-day returns (unsigned); plausible range from search summaries, papers not read in full')

def mech(m): return bool((REG.mechanism_id == m).any())

def main():
    k2 = k2_power()
    C = [
     dict(id='K1', idea='FOMC-cycle even-week dollar pattern', family='F08 sibling (S011)', G1='SIBLING_NEW_NARROW', G2='PASS on 1999-2017 (~490 weeks)',
          G3='FAIL: no FX evidence found (Cieslak-Morse-Vissing-Jorgensen 2019 is equities)', G4='PASS AUD/NZD 0.01', G5='FAIL: FOMC calendar 1999-2017 not on disk', decision='DO_NOT_RUN'),
     dict(id='K2', idea='Delayed dollar adjustment to FOMC-day 2y-yield news (Roussanov-Wang 2024 WP; Fed IFDP 2017)', family='F08/F09 sibling (S011, S012, D2-01)', G1='SIBLING_NEW_NARROW',
          G2='PASS on 1999-2017 (~152 scheduled meetings)', G3='PLAUSIBLE but thin: delayed move ~5-19 pips AUD vs 2.6-3.1-pip cost; paper finds it 2000-2008 only',
          G3b=f"FAIL: MDE {k2['mde']['n=152']['mde_aud_pips']} pips (all meetings) / {k2['mde']['n=76']['mde_aud_pips']} pips (|dy|>=5bp) vs plausible <= 19 pips",
          G4='PASS AUD 0.01, 4-day hold, stop <= 110 pips', G5='FAIL: FOMC dates and DGS2 1999-2016 not on disk (free; need owner approval)', decision='DO_NOT_RUN (underpowered even with data)'),
     dict(id='K3', idea='Turn-of-month dollar flows (daily)', family='F03 month-end flows (S004/S013)', G1='FAIL: owner excluded fixing/month-end-flow variations', G2='PASS (228 month-ends)', G3='n/a', G4='PASS', G5='PASS', decision='DO_NOT_RUN'),
     dict(id='K4', idea='12-month time-series momentum on H.10', family='F01 M01 (S001)', G1='FAIL: same narrow mechanism (N8)', G2='PASS', G3='n/a', G4='FAIL monthly unstopped', G5='PASS', decision='DO_NOT_RUN'),
     dict(id='K5', idea='Day-of-week seasonality', family='none', G1='PASS', G2='PASS', G3='FAIL: no economic mechanism', G4='PASS', G5='PASS', decision='DO_NOT_RUN'),
     dict(id='K6', idea='Multi-currency COT positioning (EUR/GBP/NZD/JPY)', family='F14 sibling (D2-12, D2-19)', G1='SIBLING', G2='PASS weekly', G3='weak (D2-12 rejected, D2-19 3 trades)', G4='PASS', G5='FAIL: only AUD COT on disk', decision='DO_NOT_RUN'),
     dict(id='K7', idea='Non-US central-bank decision own-currency drift', family='F09/F18 siblings (S012, D2-11, D2-18)', G1='SIBLING', G2='FAIL in dev (~60 events 2023-24)', G3='weak', G4='PASS', G5='FAIL: ECB/BoE/RBNZ calendars absent', decision='DO_NOT_RUN'),
     dict(id='K8', idea='Spread-widening liquidity-shock reversal (dev spread_points)', family='F13 sibling (S017, A1, D1-C)', G1='FAIL: liquidity-reversal family exhausted', G2='PASS', G3='n/a', G4='PASS', G5='PASS', decision='DO_NOT_RUN'),
     dict(id='K9', idea='Options pinning / order flow / funding stress / consensus surprises', family='F19/F21/F15/M36', G1='PASS', G2='?', G3='plausible', G4='?', G5='FAIL: data not lawfully on disk (paid or blocked)', decision='DO_NOT_RUN'),
     dict(id='K10', idea='S011 constraint-compliant single-pair FOMC pre-announcement', family='F08 (S011) - validation, not discovery', G1='NOT NEW', G2='needs independent data', G3='PLAUSIBLE (MTSV 2017)', G4='PASS if AUD/NZD 0.01, entry after 02:00 server, exit >=5 min pre-statement', G5='FAIL: independent data = reserved 2018-22 or protected 2025+', decision='BLOCKED (protocol decision)'),
    ]
    with open(HERE / 'preflight_v16.csv', 'w', newline='') as f:
        keys = ['id', 'idea', 'family', 'G1', 'G2', 'G3', 'G3b', 'G4', 'G5', 'decision']
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow({k: c.get(k, '') for k in keys}) for c in C]
    (HERE / 'k2_power.json').write_text(json.dumps(k2, indent=1)); print(json.dumps(k2, indent=1))
    for c in C: print(c['id'], c['decision'])

if __name__ == '__main__':
    main()
