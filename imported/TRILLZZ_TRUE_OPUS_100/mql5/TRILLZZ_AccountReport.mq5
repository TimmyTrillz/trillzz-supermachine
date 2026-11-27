//+------------------------------------------------------------------+
//| TRILLZZ_AccountReport.mq5  (Script, READ-ONLY)                    |
//| Summarises the owner's DEMO deal history for the four research    |
//| symbols to measure commission and swap actually charged on the    |
//| demo server. Exports AGGREGATES ONLY: no prices, no P&L series,   |
//| no login, no name, no credentials. Places NO orders.              |
//| Output: MQL5\Files\TRILLZZ_demo_costs_<server>_<time>.csv         |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

input string InpSymbols = "AUDUSD,NZDUSD,EURUSD,GBPUSD";
input string InpSuffix  = "";

string Q(string s) { StringReplace(s,"\"","\"\""); return "\""+s+"\""; }

string IsoUtc(datetime t)
  {
   MqlDateTime m; TimeToStruct(t,m);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",m.year,m.mon,m.day,m.hour,m.min,m.sec);
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
     {
      Print("TRILLZZ_AccountReport: NOT a demo account. Nothing exported.");
      return;
     }
   string server=AccountInfoString(ACCOUNT_SERVER);
   string src="server="+server+"; company="+AccountInfoString(ACCOUNT_COMPANY)+"; exporter=TRILLZZ_AccountReport v1.00 (deal-history aggregates)";
   string cap=IsoUtc(TimeGMT());
   if(!HistorySelect(0,TimeCurrent())) { Print("TRILLZZ_AccountReport: HistorySelect failed"); return; }
   string list[]; int n=StringSplit(InpSymbols,',',list);
   string fname="TRILLZZ_OPUS\\TRILLZZ_demo_costs_"+IntegerToString((long)TimeGMT())+".csv";
   int h=FileOpen(fname,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open file"); return; }
   FileWriteString(h,"category,symbol,field,value,unit,source,captured_utc,note\r\n");
   FileWriteString(h,"C_OWNER_DEMO,*,account_trade_mode,\"DEMO\",\"\","+Q(src)+","+cap+",\"ACCOUNT_TRADE_MODE\"\r\n");
   int total=HistoryDealsTotal();
   for(int i=0;i<n;i++)
     {
      string base=list[i]; StringTrimLeft(base); StringTrimRight(base);
      string sym=base+InpSuffix;
      int deals=0; double vol=0.0, comm=0.0, swp=0.0;
      for(int k=0;k<total;k++)
        {
         ulong t=HistoryDealGetTicket(k);
         if(t==0 || HistoryDealGetString(t,DEAL_SYMBOL)!=sym) continue;
         long et=HistoryDealGetInteger(t,DEAL_ENTRY);
         if(et!=DEAL_ENTRY_IN && et!=DEAL_ENTRY_OUT && et!=DEAL_ENTRY_INOUT && et!=DEAL_ENTRY_OUT_BY) continue;
         deals++; vol+=HistoryDealGetDouble(t,DEAL_VOLUME);
         comm+=HistoryDealGetDouble(t,DEAL_COMMISSION); swp+=HistoryDealGetDouble(t,DEAL_SWAP);
        }
      string note=StringFormat("%d entry/exit deals, %.2f lots in total; commission sum %.2f, swap sum %.2f (account currency)",deals,vol,comm,swp);
      if(deals==0 || vol<=0.0)
         FileWriteString(h,"C_OWNER_DEMO,"+base+",commission_usd,\"UNKNOWN\",\"USD\","+Q(src)+","+cap+","+Q("no demo deals in history: "+note)+"\r\n");
      else
        {
         double per_side_per_lot=MathAbs(comm)/vol;          // each deal is one side
         FileWriteString(h,"C_OWNER_DEMO,"+base+",commission_usd,"+Q(DoubleToString(per_side_per_lot,4))+",\"USD\","+Q(src)+","+cap+","+Q("measured from demo deals: "+note)+"\r\n");
         FileWriteString(h,"C_OWNER_DEMO,"+base+",commission_basis,"+Q(per_side_per_lot>0.0?"per_side_per_lot":"none")+",\"\","+Q(src)+","+cap+","+Q("derived from deal history")+"\r\n");
        }
     }
   FileClose(h);
   Print("TRILLZZ_AccountReport finished: ",TerminalInfoString(TERMINAL_DATA_PATH),"\\MQL5\\Files\\",fname);
  }
