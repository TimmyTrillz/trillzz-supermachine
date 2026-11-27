//+------------------------------------------------------------------+
//| TRILLZZ_EDGE2_HistCheck.mq5  (Script, READ-ONLY)                  |
//| For XAUUSD and index CFDs: number of D1 bars the terminal returns |
//| and how many calendar months 2020-01..2024-12 have at least one   |
//| D1 bar, plus whether 2026-10 has a bar (needed for a live signal). |
//| Writes ONLY counts and yes/no - no prices. No trade functions.    |
//| Refuses non-demo accounts. Run it on a SPARE chart, not the EA's. |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

string SYMS[6]={"XAUUSD","US500","USTEC","JPN225","DE40","UK100"};

int BarsInMonth(const string sym,const int y,const int m)
  {
   datetime a=StringToTime(StringFormat("%04d.%02d.01 00:00",y,m));
   int y2=y, m2=m+1; if(m2>12) { m2=1; y2++; }
   datetime b=StringToTime(StringFormat("%04d.%02d.01 00:00",y2,m2))-1;
   MqlRates r[];
   for(int t=0;t<20;t++) { int n=CopyRates(sym,PERIOD_D1,a,b,r); if(n>0) return n; Sleep(250); }
   return 0;
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_EDGE2_HistCheck: not a demo account; nothing done."); return; }
   string out="symbol,selectable,trade_mode,d1_bars,months_2020_2024_with_bars,of_60,first_month_with_bars,has_2026_10\r\n";
   for(int i=0;i<6;i++)
     {
      string s=SYMS[i];
      bool sel=SymbolSelect(s,true);
      long tm=SymbolInfoInteger(s,SYMBOL_TRADE_MODE);
      int nb=0; for(int t=0;t<20 && nb<=0;t++) { nb=Bars(s,PERIOD_D1); if(nb<=0) Sleep(250); }
      int have=0; string first="";
      for(int y=2020;y<=2024;y++) for(int m=1;m<=12;m++) if(BarsInMonth(s,y,m)>0) { have++; if(first=="") first=StringFormat("%04d-%02d",y,m); }
      bool h26=(BarsInMonth(s,2026,10)>0);
      out+=StringFormat("%s,%s,%s,%d,%d,60,%s,%s\r\n",s,(sel?"yes":"no"),EnumToString((ENUM_SYMBOL_TRADE_MODE)tm),nb,have,first,(h26?"yes":"no"));
     }
   int h=FileOpen("TRILLZZ_OPUS\\edge2\\edge2_histcheck_result.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) { FileWriteString(h,out); FileClose(h); }
   Print("TRILLZZ_EDGE2_HistCheck done: result in MQL5\\Files\\TRILLZZ_OPUS\\edge2\\edge2_histcheck_result.csv");
  }
