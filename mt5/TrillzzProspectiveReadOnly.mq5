// Prospective MT5 DEMO tick capture only. No order API, no historical import.
// Captured timestamps/specs are source observations, NOT independently verified.
#property strict
#property version "1.00"

input bool EnableCapture = false;
input bool ConfirmDemoOnly = false;
input string TickOutput = "trillzz_prospective_ticks.csv";
input string SpecOutput = "trillzz_prospective_specs.csv";
input int MaxCallbacks = 50000;

int tick_file = INVALID_HANDLE;
int count = 0;
long previous_tick_ms = 0;
long previous_observed_utc = 0;
bool stopped = false;

int OnInit()
{
   if(!EnableCapture || !ConfirmDemoOnly || MQLInfoInteger(MQL_TESTER)
      || AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO
      || MaxCallbacks < 1 || MaxCallbacks > 500000
      || TickOutput == SpecOutput || TickOutput == "" || SpecOutput == ""
      || _Symbol != "AUDUSD" && _Symbol != "USDJPY" && _Symbol != "USDCHF")
      return INIT_FAILED;
   if((long)TimeGMT() < 1795132800)
      return INIT_FAILED; // Only new observations from 2026-11-20 UTC onward.
   if(FileIsExist(TickOutput) || FileIsExist(SpecOutput))
      return INIT_FAILED; // Never overwrite previous prospective raw evidence.

   // Create the specification snapshot first. Values remain BROKER_UNVERIFIED.
   int spec = FileOpen(SpecOutput, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(spec == INVALID_HANDLE)
      return INIT_FAILED;
   FileWrite(spec, "symbol", "observed_utc_sec", "contract_size", "volume_min",
             "volume_step", "volume_max", "point", "tick_size", "tick_value",
             "swap_long", "swap_short", "base_currency", "profit_currency");
   FileWrite(spec, _Symbol, (long)TimeGMT(),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_POINT), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG), 8),
             DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT), 8),
             SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE),
             SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT));
   FileFlush(spec);
   FileClose(spec);

   tick_file = FileOpen(TickOutput, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(tick_file == INVALID_HANDLE)
      return INIT_FAILED;
   if(FileWrite(tick_file, "source_tick_ms", "bid", "ask", "flags",
                "observed_utc_sec", "server_sec") == 0)
      return INIT_FAILED;
   FileFlush(tick_file);
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(stopped || tick_file == INVALID_HANDLE)
      return;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick))
   {
      stopped = true;
      Print("TRILLZZ intake stopped: tick source unavailable");
      ExpertRemove();
      return;
   }
   long observed_utc = (long)TimeGMT();
   long provider_ms = (long)tick.time_msc;
   if(observed_utc < 1795132800 || observed_utc < previous_observed_utc
      || provider_ms <= 0 || provider_ms < previous_tick_ms)
   {
      stopped = true;
      Print("TRILLZZ intake stopped: retrospective/backward clock");
      ExpertRemove();
      return;
   }
   previous_observed_utc = observed_utc;
   previous_tick_ms = provider_ms;
   ResetLastError();
   uint written = FileWrite(tick_file, provider_ms,
                            DoubleToString(tick.bid, _Digits),
                            DoubleToString(tick.ask, _Digits), (long)tick.flags,
                            observed_utc, (long)TimeTradeServer());
   FileFlush(tick_file);
   if(written == 0 || GetLastError() != 0)
   {
      stopped = true;
      Print("TRILLZZ intake stopped: file write failure");
      ExpertRemove();
      return;
   }
   count++;
   if(count >= MaxCallbacks)
   {
      stopped = true;
      Print("TRILLZZ intake completed callback cap: ", count);
      ExpertRemove();
   }
}

void OnDeinit(const int reason)
{
   if(tick_file != INVALID_HANDLE)
   {
      FileFlush(tick_file);
      FileClose(tick_file);
   }
}
