//+------------------------------------------------------------------+
//| TRILLZZ_RiskTests.mq5  (Script)                                   |
//| Runs the Python-generated test vectors against the MQL5 risk      |
//| controller. Pure calculations: places NO orders, reads no account |
//| data. Writes MQL5\Files\TRILLZZ_risk_tests_result.csv             |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

#include "TRILLZZ_RiskController.mqh"
#include "TRILLZZ_TestVectors.mqh"

bool Near(const double a,const double b) { return MathAbs(a-b)<=1e-6*MathMax(1.0,MathAbs(b)); }

void OnStart()
  {
   int pass=0,fail=0;
   int h=FileOpen("TRILLZZ_OPUS\\TRILLZZ_risk_tests_result.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) FileWriteString(h,"group,case,expected,got,result\r\n");
   TVOrder oc[]; TV_LoadOrders(oc);
   for(int i=0;i<ArraySize(oc);i++)
     {
      RCSpec s; RCState st; RCLimits lim; double risk;
      s.contract=oc[i].contract; s.vol_min=oc[i].vol_min; s.vol_max=oc[i].vol_max; s.vol_step=oc[i].vol_step;
      s.stops_level_pips=oc[i].stops_level_pips; s.spread_pips=oc[i].spread_pips; s.slip_pips=oc[i].slip_pips;
      s.commission_usd=oc[i].commission_usd; s.basis_code=oc[i].basis_code; s.leverage=oc[i].leverage; s.trade_enabled=oc[i].trade_enabled;
      st.open_planned_risk=oc[i].open_planned_risk; st.open_notional=oc[i].open_notional; st.day_pnl=oc[i].day_pnl;
      st.total_pnl=oc[i].total_pnl; st.free_margin=oc[i].free_margin;
      lim.per_trade=oc[i].per_trade; lim.aggregate=oc[i].aggregate; lim.daily=oc[i].daily; lim.overall=oc[i].overall; lim.notional_cap=oc[i].notional_cap;
      int code=RC_CheckOrder(oc[i].lots,oc[i].stop,oc[i].price,s,st,lim,risk);
      bool ok=(code==oc[i].exp_code && Near(risk,oc[i].exp_risk));
      if(ok) pass++; else fail++;
      if(h!=INVALID_HANDLE) FileWriteString(h,StringFormat("order,%s,%s %.10f,%s %.10f,%s\r\n",oc[i].name,RC_ReasonText(oc[i].exp_code),oc[i].exp_risk,RC_ReasonText(code),risk,ok?"PASS":"FAIL"));
     }
   TVGap gc[]; TV_LoadGaps(gc);
   for(int i=0;i<ArraySize(gc);i++)
     {
      double got=RC_GapFillLoss(gc[i].stop,gc[i].gap,1.0,0.5,7.0,1,100000.0,gc[i].lots);
      bool ok=Near(got,gc[i].exp); if(ok) pass++; else fail++;
      if(h!=INVALID_HANDLE) FileWriteString(h,StringFormat("gap,%d,%.10f,%.10f,%s\r\n",i,gc[i].exp,got,ok?"PASS":"FAIL"));
     }
   TVSwap sc[]; TV_LoadSwaps(sc);
   for(int i=0;i<ArraySize(sc);i++)
     {
      int got=RC_SwapCharges(sc[i].day,sc[i].nights,sc[i].triple);
      bool ok=(got==sc[i].exp); if(ok) pass++; else fail++;
      if(h!=INVALID_HANDLE) FileWriteString(h,StringFormat("swap,%d,%d,%d,%s\r\n",i,sc[i].exp,got,ok?"PASS":"FAIL"));
     }
   TVMaxLot mc[]; TV_LoadMaxLots(mc);
   for(int i=0;i<ArraySize(mc);i++)
     {
      double got=RC_MaxLotsForRisk(mc[i].budget,mc[i].stop,1.0,0.5,7.0,1,100000.0,mc[i].vmin,mc[i].step);
      bool ok=Near(got,mc[i].exp); if(ok) pass++; else fail++;
      if(h!=INVALID_HANDLE) FileWriteString(h,StringFormat("maxlot,%d,%.10f,%.10f,%s\r\n",i,mc[i].exp,got,ok?"PASS":"FAIL"));
     }
   if(h!=INVALID_HANDLE) FileClose(h);
   string msg=StringFormat("TRILLZZ risk-controller equivalence: %d passed, %d failed. Results: MQL5\\Files\\TRILLZZ_OPUS\\TRILLZZ_risk_tests_result.csv",pass,fail);
   Print(msg); Print(msg);
  }
