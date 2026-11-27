//+------------------------------------------------------------------+
//| TRILLZZ_RiskV4_Tests.mq5  (Script, READ-ONLY, pure calculation)   |
//| Runs the shared test vectors (generated from risk_policy.py)      |
//| through the MQL5 ACCOUNT_C v4 engine and reports PASS/FAIL.       |
//| No orders, no trade functions, no prices read.                    |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"
#property script_show_inputs false
#include "TRILLZZ_RiskV4.mqh"
#include "TRILLZZ_RiskV4_Vectors.mqh"

void OnStart()
  {
   RV4Policy p; RV4MakePolicy(p,5000.0);
   int pass=0, fail=0; string firstfail="";
   for(int i=0;i<RV4_NVEC;i++)
     {
      RV4State s;
      s.equity=RV4_VEC[i][0]; s.day_pnl=RV4_VEC[i][1]; s.n_open_plus_pending=(int)RV4_VEC[i][2]; s.open_stop_risk=RV4_VEC[i][3];
      s.pending_stop_risk=RV4_VEC[i][4]; s.floating_loss=RV4_VEC[i][5]; s.realised_loss_cycle=RV4_VEC[i][6]; s.open_pending_notional=RV4_VEC[i][7];
      s.realised_phase_profit=RV4_VEC[i][8]; s.phase_target=RV4_VEC[i][9]; s.trading_days_done=(int)RV4_VEC[i][10];
      double lots=0;
      int r=RV4CheckEntry(p,s,RV4_VEC[i][11],RV4_VEC[i][12],RV4_VEC[i][13],RV4_VEC[i][14],RV4_VEC[i][15]>0.5,
                          RV4_VEC[i][16]>0.5,RV4_VEC[i][17]>0.5,(int)RV4_VEC[i][18],lots);
      bool ok=(r==(int)RV4_VEC[i][20]) && MathAbs(lots-RV4_VEC[i][19])<1e-6;
      if(ok) pass++; else { fail++; if(firstfail=="") firstfail=StringFormat("vector %d: got %s %.2f, expected %s %.2f",i,RV4ReasonName(r),lots,RV4ReasonName((int)RV4_VEC[i][20]),RV4_VEC[i][19]); }
     }
   string msg=StringFormat("TRILLZZ_RiskV4_Tests: %d / %d pass, %d fail %s",pass,RV4_NVEC,fail,firstfail);
   Print(msg);
   int h=FileOpen("TRILLZZ_OPUS\\TRILLZZ_RiskV4_Tests_result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) { FileWriteString(h,msg+"\r\n"); FileClose(h); }
  }
