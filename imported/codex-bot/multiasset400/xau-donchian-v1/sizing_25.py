"""Sizing-only rerun of frozen XAU-DONCHIAN-V1 signals at owner $25 risk cap."""
import json, math, pathlib

ROOT=pathlib.Path(__file__).parent
signals=json.loads((ROOT/"signal-preflight.json").read_text(encoding="utf-8"))["signals"]
blocks=[("2015-01-01","2017-12-31",782),("2018-01-01","2020-12-31",784)]
CAP=25.0; MIN=STEP=.01; CONTRACT=100.0; NOTIONAL_CAP=10_000.0; MARGIN_CAP=1_250.0; LEVERAGE=25.0
out={"kind":"sizing-only; no returns or benchmark scored","candidate":"XAU-DONCHIAN-V1","risk_cap_usd":CAP,"lots":{"minimum":MIN,"step":STEP,"status":"assumption from owner register until actual account is verified"},"contract_oz_per_lot":CONTRACT,"owner_constraints":{"equity_floor_usd":4700,"daily_loss_usd":100,"aggregate_open_risk_usd":50,"gross_notional_cap_usd":NOTIONAL_CAP,"margin_cap_usd":MARGIN_CAP},"margin_leverage_assumption":LEVERAGE,"fee_primary":"0.0018% per side","fee_sensitivity":"0.0016% of opening notional once","blocks":[]}

for start,end,weekdays in blocks:
    rows=[s for s in signals if start<=s["signal_date"]<=end]
    outcomes=[]
    for s in rows:
        if s.get("status")=="spread_skip":
            outcomes.append((s,"spread_skip",0.0)); continue
        if "minlot_risk" not in s or "ask_open" not in s or "bid_open" not in s:
            outcomes.append((s,"missing_entry_quote",0.0)); continue
        entry=s["ask_open"] if s["side"]>0 else s["bid_open"]
        min_notional=entry*CONTRACT*MIN
        min_margin=min_notional/LEVERAGE
        # One-position rule means aggregate risk is the single trade's risk.
        risk_min=s["minlot_risk"]
        risk_alt=s["minlot_risk_alternate_fee"]
        if risk_min>CAP+1e-9:
            outcomes.append((s,"size_infeasible",risk_min)); continue
        risk_lots=math.floor((CAP/(risk_min/MIN)+1e-12)/STEP)*STEP
        notional_lots=math.floor((NOTIONAL_CAP/(entry*CONTRACT)+1e-12)/STEP)*STEP
        margin_lots=math.floor((MARGIN_CAP*LEVERAGE/(entry*CONTRACT)+1e-12)/STEP)*STEP
        lots=min(risk_lots,notional_lots,margin_lots)
        if lots+1e-9<MIN:
            outcomes.append((s,"account_cap_skip",risk_min)); continue
        outcomes.append((s,"sized",risk_min))
    n_signal=len(rows)
    counts={k:sum(status==k for _,status,_ in outcomes) for k in ("sized","size_infeasible","spread_skip","missing_entry_quote","account_cap_skip")}
    sized=counts["sized"]
    projected=sized/weekdays*180
    out["blocks"].append({"start":start,"end":end,"weekdays":weekdays,"raw_signals":n_signal,"size_infeasible_count":counts["size_infeasible"],"size_infeasible_share_all_signals":counts["size_infeasible"]/n_signal if n_signal else None,"size_infeasible_share_with_entry_and_spread_pass":counts["size_infeasible"]/(n_signal-counts["spread_skip"]-counts["missing_entry_quote"]) if n_signal-counts["spread_skip"]-counts["missing_entry_quote"] else None,"spread_skip":counts["spread_skip"],"missing_entry_quote":counts["missing_entry_quote"],"account_cap_skip":counts["account_cap_skip"],"sized_fills":sized,"sized_fills_per_180_weekdays":projected,"hurdle_usd_per_projected_fill":400/projected if projected else None,"sized_at_minimum_count":sum(status=="sized" for _,status,_ in outcomes),"max_minimum_lot_notional_usd":max((s.get("notional",0.0) for s,status,_ in outcomes if status=="sized"),default=0.0),"max_minimum_lot_margin_usd_at_1_25":max((s.get("notional",0.0)/LEVERAGE for s,status,_ in outcomes if status=="sized"),default=0.0),"alternate_fee_sized_count":sum(1 for s in rows if "minlot_risk_alternate_fee" in s and s["minlot_risk_alternate_fee"]<=CAP and s.get("status") not in ("spread_skip","missing_entry_quote"))})

out["slower_block_projected_fills_per_180_weekdays"]=min(b["sized_fills_per_180_weekdays"] for b in out["blocks"])
out["shared_hurdle_usd_per_trade"]=400/out["slower_block_projected_fills_per_180_weekdays"] if out["slower_block_projected_fills_per_180_weekdays"] else None
out["close_condition_met"]=any(b["sized_fills_per_180_weekdays"]<10 for b in out["blocks"])
out["closure_label"]="structurally infeasible at 0.01 lot on a $5k account" if out["close_condition_met"] else None
(ROOT/"SIZING-25.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(out,indent=2))
