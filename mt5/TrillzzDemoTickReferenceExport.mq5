// Export ORIGINAL broker-provided demo ticks from terminal CopyTicksRange.
// No order API, external web calls, or Strategy Tester orders. Never runs on funded/live.
#property strict
#property script_show_inputs
#property version "1.00"

input bool EnableDemoTickExport = false;
input string OutputFile = "trillzz_demo_reference_20261123.csv";
input long FromEpochSeconds = 1795428000; // 2026-11-23 10:00:00, presumed UTC
input long ToEpochSeconds = 1795428300;   // 2026-11-23 10:05:00, presumed UTC

const long ProspectiveStart = 1795132800; // 2026-11-20 00:00:00 UTC

void OnStart()
{
   if(!EnableDemoTickExport || MQLInfoInteger(MQL_TESTER)
      || AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO
      || _Symbol != "AUDUSD")
   {
      Print("TRILLZZ tick export refused: explicitly enabled DEMO AUDUSD terminal script only");
      return;
   }
   if(FromEpochSeconds < ProspectiveStart || ToEpochSeconds <= FromEpochSeconds
      || ToEpochSeconds - FromEpochSeconds > 3600
      || ToEpochSeconds > (long)TimeGMT() + 60)
   {
      Print("TRILLZZ tick export refused: invalid or nonprospective clock interval");
      return;
   }
   if(OutputFile == "" || FileIsExist(OutputFile))
   {
      Print("TRILLZZ tick export refused: output filename missing or already present");
      return;
   }

   MqlTick ticks[];
   ResetLastError();
   int count = CopyTicksRange(_Symbol, ticks, COPY_TICKS_ALL,
                              (ulong)FromEpochSeconds * 1000,
                              (ulong)ToEpochSeconds * 1000);
   if(count <= 0 || count != ArraySize(ticks))
   {
      Print("TRILLZZ tick source unavailable/incomplete: count=", count,
            " error=", GetLastError());
      return;
   }
   // Validate provider tick clock before writing any file. Multiple ticks per ms are allowed.
   long previous = 0;
   for(int i=0; i<count; i++)
   {
      long stamp = (long)ticks[i].time_msc;
      if(stamp < FromEpochSeconds * 1000 || stamp > ToEpochSeconds * 1000
         || (i>0 && stamp<previous))
      {
         Print("TRILLZZ tick source timestamp mismatch, no export; index=", i);
         return;
      }
      previous = stamp;
   }
   ResetLastError();
   int file = FileOpen(OutputFile, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(file == INVALID_HANDLE)
   {
      Print("TRILLZZ output unavailable; error=",GetLastError());
      return;
   }
   bool success = FileWrite(file, "time_ms", "bid", "ask", "bid_update",
                             "ask_update", "available") > 0;
   for(int i=0; i<count && success; i++)
   {
      bool bid_changed = (ticks[i].flags & TICK_FLAG_BID) != 0;
      bool ask_changed = (ticks[i].flags & TICK_FLAG_ASK) != 0;
      success = FileWrite(file, (long)ticks[i].time_msc,
                          DoubleToString(ticks[i].bid, _Digits),
                          DoubleToString(ticks[i].ask, _Digits),
                          (int)bid_changed, (int)ask_changed, 1) > 0;
   }
   FileFlush(file);
   FileClose(file);
   if(!success)
   {
      Print("TRILLZZ output write error; deleting partial export");
      FileDelete(OutputFile);
      return;
   }
   Print("TRILLZZ DEMO reference tick export completed, records=",count,
         " first_time_ms=",(long)ticks[0].time_msc,
         " last_time_ms=",(long)ticks[count-1].time_msc,
         ". Server-to-UTC clock offset and completeness NOT independently verified.");
}
