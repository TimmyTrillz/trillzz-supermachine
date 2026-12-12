# Search B FX batches re-costed with shared fx_costs v2 (2026-12-12)
Tool: higher-risk/code/rp.py TIER SCRIPT (patches B's spread table, slippage, stop extra and commission to fx_costs v2; swap
model unchanged). Suffix _base / _low = fx_costs v2 tier. Suffix _stress_old = B's original run (old table ~ new stress tier;
"LEDGER_Bxx_stress_stress_old" = B's old stress, harsher than v2 stress). B21 (ML meta-label) has ledgers only.
TRADES_*.csv.gz: one row per trade, column vid = variant id, R = net R at $37.50 risk.
Result: 370 variants at v2 base; 2 discovery passers (B16 pre/post month-end w2 big), both negative in V. At v2 low: 7 D-passers,
none survive BH q 0.10 in V. Nothing validates at any tier. 27 variants are positive in both D and V at base (not significant).
