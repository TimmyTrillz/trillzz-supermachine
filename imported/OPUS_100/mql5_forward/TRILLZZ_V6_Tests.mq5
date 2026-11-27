//+------------------------------------------------------------------+
//| TRILLZZ_V6_Tests.mq5 (Script, READ-ONLY, pure calculation)        |
//| ACCOUNT_C v6 engine vs risk_policy.check_entry_v6 vectors.        |
//| No orders, no trade functions, no prices read.                    |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"
#include "TRILLZZ_RiskV6.mqh"
#include "TRILLZZ_RiskV6_Vectors.mqh"
void OnStart()
  {
   RV4Policy p; RV6MakePolicy(p,5000.0);
   int ok=0, bad=0; string first="";
   for(int i=0;i<RV6_NVEC;i++)
     {
      RV4State s;
      s.equity=RV6_VEC[i][0]; s.day_pnl=RV6_VEC[i][1]; s.n_open_plus_pending=(int)RV6_VEC[i][2]; s.open_stop_risk=RV6_VEC[i][3];
      s.pending_stop_risk=RV6_VEC[i][4]; s.floating_loss=RV6_VEC[i][5]; s.realised_loss_cycle=RV6_VEC[i][6]; s.open_pending_notional=RV6_VEC[i][7];
      s.realised_phase_profit=RV6_VEC[i][8]; s.phase_target=RV6_VEC[i][9]; s.trading_days_done=(int)RV6_VEC[i][10];
      double lots=0;
      int r=RV6CheckEntry(p,s,RV6_VEC[i][11],RV6_VEC[i][12],RV6_VEC[i][13],RV6_VEC[i][14],RV6_VEC[i][15]>0.5,RV6_VEC[i][16]>0.5,true,true,(int)RV6_VEC[i][17],lots);
      if(r==(int)RV6_VEC[i][19] && MathAbs(lots-RV6_VEC[i][18])<1e-6) ok++;
      else { bad++; if(first=="") first=StringFormat("vector %d: got %s %.2f expected %s %.2f",i,RV4ReasonName(r),lots,RV4ReasonName((int)RV6_VEC[i][19]),RV6_VEC[i][18]); }
     }
   string msg=StringFormat("TRILLZZ_V6_Tests: risk v6 %d/%d pass. %s",ok,RV6_NVEC,first);
   Print(msg);
   int h=FileOpen("TRILLZZ_OPUS\\TRILLZZ_V6_Tests_result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) { FileWriteString(h,msg+"\r\n"); FileClose(h); }
  }
