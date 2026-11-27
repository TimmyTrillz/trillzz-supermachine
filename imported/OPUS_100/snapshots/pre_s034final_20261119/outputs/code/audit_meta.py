"""Audit metadata: research-confidence grades, families/clusters, status notes. Hand-assigned judgments, documented in RESEARCH_EVIDENCE.md.

Confidence grade = confidence that the MECHANISM is a documented, tradeable effect at M15/after retail costs
(NOT confidence in my backtest):  C0 = no source found (hypothesis / generic technical rule);
C1 = indirect source (abstract-level only; different market, horizon, or variable); C2 = direct evidence on same market and horizon (none).
"""
CONF = {
 "S001": ("C1", "Moskowitz et al seed (not re-read) + Menkhoff abstract: futures/monthly horizon, not M15 spot"),
 "S002": ("C0", "generic z-score reversion; no source"),
 "S003": ("C1", "Ito-Hashimoto/Andersen-Bollerslev: volatility/activity timing only, not direction"),
 "S004": ("C1", "volatility clustering literature: forecasts volatility, not direction"),
 "S005": ("C1", "Verdelhan 2018: common dollar factor exists (contemporaneous); residual convergence untested by source"),
 "S006": ("C1", "intraday periodicity is documented for volatility, not for return sign"),
 "S007": ("C0", "overreaction/liquidity story, no source"),
 "S008": ("C0", "Krohn et al abstract unreadable (403); direction unverified"),
 "S009": ("C1", "Osler 2003: stop orders cluster beyond levels; order data not available here"),
 "S010": ("C0", "EMA pullback = generic technical rule; only loosely related to trend persistence"),
 "S011": ("C1", "activity jump at open (volatility), direction not supported"),
 "S012": ("C0", "no source"),
 "S013": ("C0", "Ito-Hashimoto actually report no late-NY activity rise; no source for drift"),
 "S014": ("C0", "lead-lag at M15 unsupported; likely arbitraged below M15"),
 "S015": ("C0", "no source; cointegration of AUD/NZD asserted not tested"),
 "S016": ("C0", "generic regime switch"),
 "S017": ("C0", "NR7/inside bar is folklore technical analysis"),
 "S018": ("C0", "RSI(2) is folklore technical analysis"),
 "S019": ("C1", "Osler 2003: take-profit clusters at round numbers (1999-2000 dealer data)"),
 "S020": ("C0", "no source"),
 "S021": ("C1", "Breedon-Ranaldo (home-hours depreciation) is related but not this signal; abstract-level"),
 "S022": ("C1", "volume-volatility link (Ito-Hashimoto); tick volume is a quote count proxy"),
 "S023": ("C1", "TSMOM literature (futures, monthly); multi-day M15 channel is an adaptation"),
 "S024": ("C0", "generic squeeze indicator"),
 "S025": ("C0", "equity skewness analogy, no FX source"),
 "S026": ("C1", "Lo-MacKinlay variance ratio (equities, weekly); trading rule is mine"),
 "S027": ("C0", "no source"),
 "S028": ("C0", "no source (Breedon-Ranaldo related only loosely)"),
 "S029": ("C1", "Osler stop clustering + trend persistence; weekly levels are my choice"),
 "S030": ("C1", "Melvin-Prins month-end fix flows; their variable (equity returns) unavailable, proxy unvalidated"),
}
# mechanism cluster (primary), used by distinctness audit. Judgment-based, see DISTINCTNESS_AUDIT.csv notes.
CLUSTER = {
 "S001": "A_trend_momentum", "S023": "A_trend_momentum", "S010": "A_trend_momentum", "S029": "A_trend_momentum",
 "S003": "B_range_breakout", "S004": "B_range_breakout", "S011": "B_range_breakout", "S017": "B_range_breakout",
 "S024": "B_range_breakout", "S022": "B_range_breakout",
 "S016": "C_regime_switch", "S026": "C_regime_switch",
 "S002": "D_short_horizon_reversion", "S007": "D_short_horizon_reversion", "S018": "D_short_horizon_reversion",
 "S027": "D_short_horizon_reversion", "S025": "D_short_horizon_reversion",
 "S009": "E_level_rejection_sweep", "S019": "E_level_rejection_sweep", "S012": "E_level_rejection_sweep",
 "S005": "F_cross_pair", "S014": "F_cross_pair", "S015": "F_cross_pair", "S028": "F_cross_pair",
 "S006": "G_clock_time_flow", "S008": "G_clock_time_flow", "S013": "G_clock_time_flow", "S020": "G_clock_time_flow",
 "S021": "G_clock_time_flow", "S030": "G_clock_time_flow",
}

def STATUS_NOTE(sid, vi, sel, decision):
    base = decision
    if not sel:
        return "Non-selected variant (2023 base net lower than selected variant); retained as an original trial. Strategy-level decision: " + base
    return base
