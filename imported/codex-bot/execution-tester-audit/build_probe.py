"""Add tester-only observations and two controlled scenarios to a v1 copy."""

from pathlib import Path
import sys


def replace_once(code, before, after):
    if code.count(before) != 1:
        raise ValueError(f"Expected exactly one source anchor: {before}")
    return code.replace(before, after, 1)


source, output = map(Path, sys.argv[1:])
code = source.read_text(encoding="utf-8-sig")
code = replace_once(code, "const double Pip=", """input double AuditMinimumLot=0;
input bool AuditRestart=false;
bool probe_open_restart=false, probe_closed_restart=false;
const double Pip=""")
code = replace_once(code, '   if(volume<SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN))', """   const double venue_min=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   const double applied_min=MathMax(venue_min,AuditMinimumLot);
   PrintFormat("PROBE size side=%s bid=%.5f ask=%.5f request=%.5f sl=%.5f budget=%.2f per_lot=%.2f step=%.4f venue_min=%.4f applied_min=%.4f volume=%.4f risk=%.2f next_risk=%.2f minimum_risk=%.2f",
               buy?"buy":"sell",tick.bid,tick.ask,price,stop,budget,cost_per_lot,step,venue_min,applied_min,volume,volume*cost_per_lot,(volume+step)*cost_per_lot,applied_min*cost_per_lot);
   if(volume<applied_min)""")
code = replace_once(code, '   const uint code=trade.ResultRetcode();', """   PrintFormat("PROBE response side=%s request=%.5f sl=%.5f tp=%.5f fill=%.5f volume=%.4f ret=%u",
               buy?"buy":"sell",price,stop,take,trade.ResultPrice(),volume,trade.ResultRetcode());
   const uint code=trade.ResultRetcode();""")
code = replace_once(code, '   if(side==DEAL_ENTRY_IN)', """   MqlTick quote;
   if(SymbolInfoTick(_Symbol,quote))
      PrintFormat("PROBE deal entry=%d type=%d reason=%d price=%.5f bid=%.5f ask=%.5f volume=%.4f at=%s",
                  (int)side,(int)HistoryDealGetInteger(tx.deal,DEAL_TYPE),(int)HistoryDealGetInteger(tx.deal,DEAL_REASON),
                  price,quote.bid,quote.ask,HistoryDealGetDouble(tx.deal,DEAL_VOLUME),TimeToString(at,TIME_DATE|TIME_SECONDS));
   if(side==DEAL_ENTRY_IN)""")
code = replace_once(code, '   tester=(bool)MQLInfoInteger(MQL_TESTER);', """   tester=(bool)MQLInfoInteger(MQL_TESTER);
   if(!tester) return INIT_PARAMETERS_INCORRECT;""")
code = replace_once(code, 'void OnTick() { Run(true); }', """void OnTick()
{
   if(AuditRestart && (!probe_open_restart || !probe_closed_restart))
   {
      MqlTick tick;
      ulong ticket=0;
      if(SymbolInfoTick(_Symbol,tick))
      {
         MqlDateTime london;
         TimeToStruct(LondonTime(UtcTime(tick.time)),london);
         const bool owned=OwnPosition(ticket);
         const bool open_case=!probe_open_restart && owned && tracked_id>0;
         const bool closed_case=probe_open_restart && !probe_closed_restart && !owned &&
            entry_time>0 && tracked_id==0 && DateKey(LondonTime(UtcTime(entry_time)))==DateKey(LondonTime(UtcTime(tick.time))) &&
            london.hour*60+london.min<630;
         if(open_case || closed_case)
         {
            if(open_case) probe_open_restart=true;
            if(closed_case) probe_closed_restart=true;
            // Preserve the tester account, deals and broker stop. Reset the v1 EA's RAM to its load defaults.
            OnDeinit(REASON_RECOMPILE);
            history_dirty=true; history_ok=false; entered=false; stopped=false;
            news_ok=false; request_pending=false; audit=INVALID_HANDLE; guard=INVALID_HANDLE;
            server_day=-1; london_day=-1; filled_days=0; daily_locked_on=-1;
            daily_closed=0; phase_closed=0; positive=0; quick_positive=0;
            tester_fees=0; submitted_budget=0; news_from=0; news_until=0; ArrayFree(events);
            signal_bar=0; attempted=0; last_minute=0; warning_day=0;
            signal_buy=false; signal_close=0; signal_stop=0; lock_key="";
            tracked_id=0; minimum_move=0; maximum_move=0; trade_peak=0; trade_drawdown=0;
            stop_requested=0; entry_price=0; entry_volume=0; entry_time=0; entry_direction=0;
            last_entry=0; last_close_attempt=0; last_close_ticket=0;
            const int init_result=OnInit();
            if(init_result==INIT_SUCCEEDED) Run(true);
            const bool still_owned=OwnPosition(ticket);
            const double restored_stop=still_owned ? PositionGetDouble(POSITION_SL) : 0;
            PrintFormat("PROBE restart case=%s init=%d history_ok=%d entered=%d owned_before=%d owned_after=%d stop=%.5f tracked_id=%I64u submitted_budget=%.2f",
                        open_case?"open":"closed",init_result,history_ok,entered,owned,still_owned,restored_stop,tracked_id,submitted_budget);
            if(init_result!=INIT_SUCCEEDED) TesterStop();
            return;
         }
      }
   }
   Run(true);
}""")
output.write_text(code, encoding="utf-8")
