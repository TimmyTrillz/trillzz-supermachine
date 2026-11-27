//+------------------------------------------------------------------+
//| TRILLZZ_HistCheck.mq5  (Script, READ-ONLY)                        |
//| For the 7 CVM pairs: number of D1 bars the terminal returns, and   |
//| whether a D1 bar exists in 2026-10, 2025-10 and 2021-10.           |
//| Writes ONLY yes/no and bar counts - no price values.               |
//| No orders, no trade functions. Refuses non-demo accounts.          |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

string PAIRS[7]={"AUDUSD","NZDUSD","GBPUSD","USDJPY","USDCHF","USDCAD","EURUSD"};
string MONTHS[3]={"2026.10","2025.10","2021.10"};

int BarsInMonth(const string sym,const string ym)
  {
   datetime a=StringToTime(ym+".01 00:00");
   MqlDateTime m; TimeToStruct(a,m); m.mon++; if(m.mon>12) { m.mon=1; m.year++; }
   datetime b=StructToTime(m)-1;
   MqlRates r[];
   for(int t=0;t<40;t++) { int n=CopyRates(sym,PERIOD_D1,a,b,r); if(n>0) return n; Sleep(500); }   // allow the terminal to load history
   return 0;
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_HistCheck: not a demo account; nothing done."); return; }
   string out="symbol,d1_bars,has_2026_10,has_2025_10,has_2021_10\r\n"; int ok=0;
   for(int i=0;i<7;i++)
     {
      SymbolSelect(PAIRS[i],true);
      int nb=0; for(int t=0;t<40 && nb<=0;t++) { nb=Bars(PAIRS[i],PERIOD_D1); if(nb<=0) Sleep(500); }
      string row=PAIRS[i]+","+IntegerToString(nb); bool all=true;
      for(int j=0;j<3;j++) { bool has=(BarsInMonth(PAIRS[i],MONTHS[j])>0); row+=(has?",yes":",no"); if(!has) all=false; }
      if(all) ok++;
      out+=row+"\r\n";
     }
   out+=StringFormat("pairs_with_all_three_months,%d,of,7\r\n",ok);
   int h=FileOpen("TRILLZZ_OPUS\\forward\\CVM\\histcheck_result.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) { FileWriteString(h,out); FileClose(h); }
   Print("TRILLZZ_HistCheck done: ",ok,"/7 pairs have all three months");
  }
