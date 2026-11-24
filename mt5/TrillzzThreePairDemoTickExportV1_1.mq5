// V1.01 stricter guards; V1.00 preserved as separately compiled evidence.
// Prospective THREE-SYMBOL MetaQuotes-DEMO tick export, no trade/order interface.
// Does NOT prove UTC clock mapping, arrival latency, or broker execution parity.
#property strict
#property script_show_inputs
#property version "1.01"

input bool EnableThreePairExport = false;
input long FromServerEpochSeconds = 1795564800; // 2026-11-25 00:00, server epoch, UTC not verified.
input long ToServerEpochSeconds   = 1795568400; // exactly 60 min, end exclusive.
input string UniqueOutputPrefix  = "TRZ_TRI_20261125_0000";

const long MinAllowedServerEpochSeconds = 1795564800;

bool CheckSymbol(const string name,const string base,const string quote)
{
   if(!SymbolInfoInteger(name,SYMBOL_SELECT))
   {
      Print("TRZ_TRI missing Market Watch symbol: ",name);
      return false;
   }
   if(SymbolInfoString(name,SYMBOL_CURRENCY_BASE)!=base
      || SymbolInfoString(name,SYMBOL_CURRENCY_PROFIT)!=quote
      || SymbolInfoDouble(name,SYMBOL_TRADE_CONTRACT_SIZE)<=0.0)
   {
      Print("TRZ_TRI unexpected symbol contract: ",name);
      return false;
   }
   return true;
}

void OnStart()
{
   if(!EnableThreePairExport || MQLInfoInteger(MQL_TESTER)
      || AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
   {
      Print("TRZ_TRI refused: explicitly enabled DEMO terminal script only");
      return;
   }
   if(FromServerEpochSeconds<MinAllowedServerEpochSeconds
      || ToServerEpochSeconds<=FromServerEpochSeconds
      || ToServerEpochSeconds-FromServerEpochSeconds>3600
      || ToServerEpochSeconds>(long)TimeCurrent())
   {
      Print("TRZ_TRI refused: out-of-scope, future, or >1-hour time window");
      return;
   }
   if(UniqueOutputPrefix=="" || StringFind(UniqueOutputPrefix,"/")>=0
      || StringFind(UniqueOutputPrefix,"\\")>=0
      || StringFind(UniqueOutputPrefix,":")>=0)
   {
      Print("TRZ_TRI refused: invalid output prefix");
      return;
   }
   string symbols[3]={"AUDUSD","AUDJPY","USDJPY"};
   string bases[3]={"AUD","AUD","USD"};
   string quotes[3]={"USD","JPY","JPY"};
   for(int s=0;s<3;s++)
   {
      if(!CheckSymbol(symbols[s],bases[s],quotes[s]))
         return;
      string target=UniqueOutputPrefix+"_"+symbols[s]+".csv";
      if(FileIsExist(target))
      {
         Print("TRZ_TRI refused existing output: ",target);
         return;
      }
   }

   // CopyTicksRange has an INCLUSIVE to_msc bound, hence minus 1ms.
   ulong first=(ulong)FromServerEpochSeconds*1000;
   ulong last=(ulong)ToServerEpochSeconds*1000-1;
   for(int s=0;s<3;s++)
   {
      string symbol=symbols[s];
      MqlTick ticks[];
      ResetLastError();
      int n=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,first,last);
      int source_error=GetLastError();
      if(n<=0 || source_error!=0 || n!=ArraySize(ticks) || n>500000)
      {
         Print("TRZ_TRI source unavailable/oversized for ",symbol,
               " records=",n," error=",source_error,". Existing files, if any, remain partial evidence.");
         return;
      }
      long prior=0;
      for(int i=0;i<n;i++)
      {
         long stamp=(long)ticks[i].time_msc;
         if(stamp<(long)first || stamp>(long)last || (i>0 && stamp<prior))
         {
            Print("TRZ_TRI bad tick clock for ",symbol," row=",i);
            return;
         }
         prior=stamp;
      }
      string path=UniqueOutputPrefix+"_"+symbol+".csv";
      ResetLastError();
      int file=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI,';');
      if(file==INVALID_HANDLE)
      {
         Print("TRZ_TRI FileOpen failed ",path," error=",GetLastError());
         return;
      }
      bool ok=FileWrite(file,"time_ms","bid","ask","bid_update","ask_update","available")>0;
      int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
      for(int i=0;i<n && ok;i++)
      {
         MqlTick q=ticks[i];
         int bid_changed=((q.flags & TICK_FLAG_BID)!=0) ? 1 : 0;
         int ask_changed=((q.flags & TICK_FLAG_ASK)!=0) ? 1 : 0;
         ok=FileWrite(file,(long)q.time_msc,DoubleToString(q.bid,digits),
                      DoubleToString(q.ask,digits),bid_changed,ask_changed,1)>0;
      }
      FileFlush(file);
      FileClose(file);
      if(!ok)
      {
         Print("TRZ_TRI write failed; partial output is NOT approved: ",path);
         return;
      }
      Print("TRZ_TRI exported ",symbol," count=",n,
            " first_server_ms=",(long)ticks[0].time_msc,
            " last_server_ms=",(long)ticks[n-1].time_msc,
            " output=",path);
   }
   Print("TRZ_TRI DEMO export complete. Source clock UTC, receipt latency, and full-feed completeness remain UNVERIFIED. No orders.");
}
