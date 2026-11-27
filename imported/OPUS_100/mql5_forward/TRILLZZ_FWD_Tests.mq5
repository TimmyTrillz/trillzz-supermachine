//+------------------------------------------------------------------+
//| TRILLZZ_FWD_Tests.mq5  (Script, READ-ONLY, pure calculation)      |
//| 1) ACCOUNT_C v5 risk vectors (from risk_policy.check_entry_v5)     |
//| 2) CVM signal vectors: every month 1976-2024 (from cvm_long_run)   |
//| No orders, no trade functions, no prices read.                     |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"
#include "TRILLZZ_RiskV5.mqh"
#include "TRILLZZ_CVM_Signal.mqh"
#include "TRILLZZ_RiskV5_Vectors.mqh"
#include "TRILLZZ_CVM_SignalVectors.mqh"

void OnStart()
  {
   RV4Policy p; RV4MakePolicy(p,5000.0);
   int rp=0, rf=0; string rfirst="";
   for(int i=0;i<RV5_NVEC;i++)
     {
      RV4State s;
      s.equity=RV5_VEC[i][0]; s.day_pnl=RV5_VEC[i][1]; s.n_open_plus_pending=(int)RV5_VEC[i][2]; s.open_stop_risk=RV5_VEC[i][3];
      s.pending_stop_risk=RV5_VEC[i][4]; s.floating_loss=RV5_VEC[i][5]; s.realised_loss_cycle=RV5_VEC[i][6]; s.open_pending_notional=RV5_VEC[i][7];
      s.realised_phase_profit=RV5_VEC[i][8]; s.phase_target=RV5_VEC[i][9]; s.trading_days_done=(int)RV5_VEC[i][10];
      double lots=0;
      int r=RV5CheckEntry(p,s,RV5_VEC[i][11],RV5_VEC[i][12],RV5_VEC[i][13],RV5_VEC[i][14],RV5_VEC[i][15]>0.5,RV5_VEC[i][16]>0.5,true,true,(int)RV5_VEC[i][17],lots);
      if(r==(int)RV5_VEC[i][19] && MathAbs(lots-RV5_VEC[i][18])<1e-6) rp++;
      else { rf++; if(rfirst=="") rfirst=StringFormat("risk vector %d: got %s %.2f expected %s %.2f",i,RV4ReasonName(r),lots,RV4ReasonName((int)RV5_VEC[i][19]),RV5_VEC[i][18]); }
     }
   int sp=0, sf=0; string sfirst="";
   for(int v=0;v<CVM_NVEC;v++)
     {
      CVMInputs x; int c=1;
      for(int i=0;i<CVM_NC;i++)
        { x.S[i]=CVM_VEC[v][c]; x.S12[i]=CVM_VEC[v][c+1]; x.S60[i]=CVM_VEC[v][c+2]; x.rate[i]=CVM_VEC[v][c+3]; x.cpi[i]=CVM_VEC[v][c+4]; x.cpi60[i]=CVM_VEC[v][c+5]; c+=6; }
      x.usd_rate=CVM_VEC[v][c]; x.usd_cpi=CVM_VEC[v][c+1]; x.usd_cpi60=CVM_VEC[v][c+2]; c+=3;
      int sc[3], sd[3]; double score[CVM_NC]; bool el[CVM_NC];
      for(int j=0;j<3;j++) { sc[j]=-1; sd[j]=0; }
      CVMSelect(x,3,sc,sd,score,el);
      bool ok=true;
      for(int j=0;j<3;j++) if(sc[j]!=(int)CVM_VEC[v][c+2*j] || sd[j]!=(int)CVM_VEC[v][c+2*j+1]) ok=false;
      if(ok) sp++; else { sf++; if(sfirst=="") sfirst=StringFormat("signal vector month_index %d: got %d/%d %d/%d %d/%d",(int)CVM_VEC[v][0],sc[0],sd[0],sc[1],sd[1],sc[2],sd[2]); }
     }
   string msg=StringFormat("TRILLZZ_FWD_Tests: risk v5 %d/%d pass; CVM signals %d/%d pass. %s %s",rp,RV5_NVEC,sp,CVM_NVEC,rfirst,sfirst);
   Print(msg);
   int h=FileOpen("TRILLZZ_OPUS\\TRILLZZ_FWD_Tests_result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) { FileWriteString(h,msg+"\r\n"); FileClose(h); }
  }
