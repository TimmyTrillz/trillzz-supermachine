"""Pre-registered candidate universe S001-S100 (written BEFORE any strategy was tested).
status: IMPLEMENT_BATCH1 (first 10), PLANNED (implementable with available data), BLOCKED (needs unavailable data).
Many PLANNED ideas may later be merged/rejected as not distinct from another; the final distinct count is reported in FINAL_STATUS.md."""
import csv, os
C = [
# id, family, name, status, sources
(1,"trend","Time-series momentum: sign of trailing N-day return, hold 1 day","IMPLEMENT_BATCH1","R02;R05"),
(2,"mean-reversion","Intraday z-score fade in low-activity hours","IMPLEMENT_BATCH1","R11;R01"),
(3,"fixing","Post-London-fix reversal of cross-pair USD move","IMPLEMENT_BATCH1","R03"),
(4,"vol-compression","Range-compression (percentile) then breakout","IMPLEMENT_BATCH1","R08"),
(5,"session","Asian-range breakout at London open","IMPLEMENT_BATCH1","R01;R09"),
(6,"cross-pair","AUD/NZD lead-lag catch-up","IMPLEMENT_BATCH1","(hypothesis; no peer-reviewed source checked)"),
(7,"vol-shock","Wide-range shock-bar continuation","IMPLEMENT_BATCH1","R08;R09"),
(8,"seasonality","Same-time-of-day persistence (trailing 20-day slot return)","IMPLEMENT_BATCH1","R11;R01"),
(9,"range-exhaustion","Late-day fade after move exceeds multiple of average daily range","IMPLEMENT_BATCH1","(hypothesis)"),
(10,"gap","Monday-open weekend gap fade","IMPLEMENT_BATCH1","(hypothesis)"),
]
names = {
11:("trend","Donchian 5-day channel breakout"),12:("trend","Efficiency-ratio-gated continuation"),13:("trend","USD-factor momentum (mean of 4 pairs)"),
14:("cross-sectional","Cross-sectional currency momentum rank (R06)"),15:("trend","H4 EMA slope trend (completed H4 only)"),16:("seasonality","Monday-open weekly drift"),
17:("trend","Consecutive-hour run continuation"),18:("trend","H4 trend pullback to mean"),19:("breakout","Prior-day high/low breakout with vol-ratio gate"),20:("breakout","Weekly high/low breakout"),
21:("regime","Variance-ratio>1 gated trend (R07)"),22:("regime","Rolling autocorrelation-sign adaptive"),23:("trend","Trailing-Sharpe-scaled drift"),24:("trend","Momentum acceleration (5d vs 10d)"),
25:("mean-reversion","Overnight reversal at day open"),26:("mean-reversion","Tick-volume-weighted deviation fade"),27:("mean-reversion","Keltner extreme fade in low-VR regime"),28:("mean-reversion","False-break reversal of prior-day extreme"),
29:("mean-reversion","Pin-bar rejection at 20-day extreme"),30:("mean-reversion","Floor-pivot reversion"),31:("mean-reversion","Round-number magnet fade"),32:("mean-reversion","Asian-range fade"),
33:("mean-reversion","3-sigma hourly overshoot fade"),34:("mean-reversion","Weekly-range extreme reversion into Friday"),35:("cross-pair","EUR-GBP ratio z-score reversion"),36:("cross-pair","AUD-NZD ratio reversion"),
37:("seasonality","Friday-afternoon position-squaring reversion"),38:("mean-reversion","Pullback after 2-day trend in range regime"),
39:("seasonality","Local-hours depreciation (R10)"),40:("session","London-open first-30min continuation"),41:("session","NY-open first-30min continuation"),42:("session","NY-open reversal of London morning move"),
43:("session","Late-NY low-liquidity drift"),44:("session","Asian-session AUD/NZD drift"),45:("seasonality","Day-of-week bias (trailing 8 weeks)"),46:("seasonality","Turn-of-month USD flow"),
47:("seasonality","Month-end rebalancing window"),48:("fixing","Pre-fix drift into 16:00 London"),49:("fixing","Tokyo-fix window (timestamp-uncertain)"),50:("session","NY 10:00 data-hour breakout proxy (no calendar)"),
51:("session","Asia-return predicts London direction"),52:("session","Overlap-hour trade with vol filter"),
53:("vol-compression","NR7 daily narrow-range breakout"),54:("vol-compression","H1 inside-bar breakout"),55:("vol-compression","Bollinger-bandwidth squeeze breakout"),56:("vol-compression","ATR-ratio expansion after contraction"),
57:("vol-regime","GARCH-style vol-forecast-gated trend"),58:("vol-regime","Low-predicted-vol range fade"),59:("vol-regime","Vol-of-vol spike fade"),60:("microstructure","Realised-skew reversal"),
61:("vol-shock","Close-at-extreme wide-bar continuation"),62:("mean-reversion","Stop-run sweep reversal"),63:("vol-shock","Post-spike cooling reversion after 30 min"),64:("cross-pair","Dispersion-across-pairs regime switch"),
65:("cross-pair","Correlation-breakdown reversion"),66:("volume","Tick-volume surge continuation"),
67:("cross-pair","EUR leads GBP lead-lag"),68:("cross-pair","GBP leads EUR lead-lag"),69:("cross-pair","USD-breadth extreme fade"),70:("cross-pair","USD-breadth continuation"),
71:("cross-pair","Commodity-FX vs EUR/GBP divergence"),72:("cross-pair","Relative-strength triangle (4 pairs)"),73:("cross-pair","Rolling-beta residual reversion AUD vs NZD"),74:("cross-pair","PCA first-factor residual reversion"),
75:("cross-sectional","Daily relative-strength rotation"),76:("cross-pair","Dispersion proxy"),77:("cross-pair","Cross-pair tick-volume divergence"),78:("cross-pair","Correlation-regime momentum"),
79:("volume","Tick-volume-confirmed breakout"),80:("volume","Low-volume drift reversion"),81:("volume","Volume-spike exhaustion fade"),82:("microstructure","Amihud-style impact reversion"),
83:("microstructure","Close-location-value persistence"),84:("microstructure","Wick-asymmetry order-flow proxy"),85:("microstructure","Up/down tick-volume imbalance proxy"),
86:("microstructure","spread_points regime (untrusted data - likely BLOCKED)"),
87:("risk-constrained","Vol-parity multi-day trend with daily loss cap"),88:("meta-labelling","Triple-barrier meta-labelled momentum"),89:("seasonality","Day-range-position continuation at NY open"),
}
blocked = {
90:("macro","Carry (needs historical rates/funding)"),91:("macro","NFP release reaction (needs point-in-time calendar)"),92:("macro","CPI release reaction"),93:("macro","Central-bank decision drift"),
94:("order-flow","Order-flow imbalance (needs flow data)"),95:("options","Risk-reversal skew (needs options data)"),96:("positioning","CFTC COT positioning"),97:("macro","Real-rate differential"),
98:("macro","Terms-of-trade / commodity price link"),99:("tick","Bid+Ask tick microstructure"),100:("news","News/sentiment NLP"),
}
for k,(f,n) in names.items(): C.append((k,f,n,"PLANNED","TBD"))
for k,(f,n) in blocked.items(): C.append((k,f,n,"BLOCKED_DATA","R09 (announcements)" if f=="macro" else "n/a"))
C.sort(key=lambda r: r[0])
assert [r[0] for r in C] == list(range(1,101))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'CANDIDATE_REGISTRY.csv')
with open(out,'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(["candidate_id","family","idea","status_at_registration","sources"])
    for r in C: w.writerow(["S%03d"%r[0],r[1],r[2],r[3],r[4]])
print(len(C))
