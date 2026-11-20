// Prospective, local demo quote observation only. No trade calls.
#property strict
#property version "1.00"

input bool EnableReadOnlyRecording = false;
input string OutputFile = "trillzz_forward_quotes.csv";

int capture = INVALID_HANDLE;
ulong sequence = 0;

bool IsLocalDemo()
{
   return !MQLInfoInteger(MQL_TESTER)
          && AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO;
}

int OnInit()
{
   if(!EnableReadOnlyRecording || !IsLocalDemo() || FileIsExist(OutputFile))
      return INIT_FAILED;
   capture = FileOpen(OutputFile, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(capture == INVALID_HANDLE)
      return INIT_FAILED;
   if(FileWrite(capture, "sequence", "received_utc_s", "monotonic_ms",
                "symbol", "source_time_ms", "bid", "ask", "bid_updated", "ask_updated") == 0)
      return INIT_FAILED;
   FileFlush(capture);
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(!IsLocalDemo() || capture == INVALID_HANDLE)
   {
      ExpertRemove();
      return;
   }
   datetime received_utc = TimeGMT();
   ulong monotonic = GetTickCount64();
   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote))
   {
      Print("Quote capture stopped: terminal tick unavailable");
      ExpertRemove();
      return;
   }
   ResetLastError();
   bool ok = FileWrite(capture, ++sequence, (long)received_utc, monotonic,
                       _Symbol, quote.time_msc, quote.bid, quote.ask,
                       (int)((quote.flags & TICK_FLAG_BID) != 0),
                       (int)((quote.flags & TICK_FLAG_ASK) != 0)) > 0;
   FileFlush(capture);
   if(!ok || GetLastError() != 0)
   {
      Print("Quote capture stopped: local output error");
      ExpertRemove();
   }
}

void OnDeinit(const int reason)
{
   if(capture != INVALID_HANDLE)
      FileClose(capture);
}
