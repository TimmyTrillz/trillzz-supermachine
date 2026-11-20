// Tester-only AUDUSD virtual execution. This file has no order interface.
#property strict
#property version "2.00"
#property tester_file "trillzz_signals.csv"

input bool EnablePaperReplay = false;
input string SignalFile = "trillzz_signals.csv";
input string PaperLedger = "trillzz_virtual_ledger.csv";
input int MaxHoldHours = 12;
input bool ConfirmProvisionalTesterClock = false;

const double Pip = 0.0001;
const double Units = 1000.0;
const double Fee = 0.10;
const double Reserve = 6.20;  // 40 pip stop + 20 pip buffer + 1 exit slip + fee.
int signals = INVALID_HANDLE;
int ledger = INVALID_HANDLE;
datetime next_signal = 0;
datetime last_signal = 0;
datetime entered = 0;
long provider_day = -1;
long last_tick_ms = 0;
int next_side = 0;
int side = 0;
double entry = 0;
double stop_price = 0;
double trade_cap = 0;
double equity = 5000;
double daily_losses = 0;
bool halted = false;

long RiskDay(const datetime stamp)
{
   return ((long)stamp - 17 * 3600) / 86400;
}

void LoadSignal()
{
   next_signal = 0;
   if(FileIsEnding(signals))
      return;
   double raw_stamp = FileReadNumber(signals);
   double raw_side = FileReadNumber(signals);
   if(!MathIsValidNumber(raw_stamp) || raw_stamp <= 0 || raw_stamp != MathFloor(raw_stamp)
      || (raw_side != 1 && raw_side != -1) || (datetime)raw_stamp <= last_signal)
   {
      halted = true;
      return;
   }
   next_signal = (datetime)raw_stamp;
   next_side = (int)raw_side;
   last_signal = next_signal;
}

bool Record(const string kind, const datetime stamp, const int direction,
            const double price, const double pnl, const double bid, const double ask)
{
   ResetLastError();
   bool written = FileWrite(ledger, kind, (long)stamp, direction, price, pnl, equity, daily_losses, bid, ask) > 0;
   FileFlush(ledger);
   if(!written || GetLastError() != 0)
   {
      halted = true;
      Print("Paper ledger I/O failed; new virtual positions disabled");
      return false;
   }
   return true;
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || !EnablePaperReplay || !ConfirmProvisionalTesterClock || MaxHoldHours < 1 || MaxHoldHours > 12)
      return INIT_FAILED;
   if(SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE) != "AUD"
      || SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT) != "USD"
      || SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE) != 100000.0
      || MathAbs(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN) - 0.01) > 1e-9
      || SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX) < 0.01
      || SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP) <= 0)
      return INIT_FAILED;
   if(FileIsExist(PaperLedger) || SignalFile == PaperLedger)
      return INIT_FAILED;  // An existing ledger requires offline review, never reset it.
   signals = FileOpen(SignalFile, FILE_READ | FILE_CSV | FILE_ANSI, ';');
   if(signals == INVALID_HANDLE)
      return INIT_FAILED;
   ledger = FileOpen(PaperLedger, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(ledger == INVALID_HANDLE)
      return INIT_FAILED;
   if(FileWrite(ledger, "event", "tester_time", "direction", "price",
                "pnl_usd", "equity_usd", "gross_daily_loss", "bid", "ask") == 0)
      return INIT_FAILED;
   LoadSignal();
   return halted ? INIT_FAILED : INIT_SUCCEEDED;
}

void OnTick()
{
   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote) || quote.time <= 0
      || quote.time_msc <= 0 || !MathIsValidNumber(quote.bid) || !MathIsValidNumber(quote.ask)
      || quote.bid <= 0 || quote.ask <= quote.bid)
      return;
   if(quote.time_msc < last_tick_ms)
   {
      halted = true;
      Record("clock_halt", quote.time, side, 0, 0, quote.bid, quote.ask);
      return;
   }
   last_tick_ms = quote.time_msc;
   long day = RiskDay(quote.time);
   if(day != provider_day)
   {
      if(provider_day != -1 && day < provider_day)
      {
         halted = true;
         return;
      }
      provider_day = day;
      daily_losses = 0;
   }
   if(side != 0)
   {
      double closing_side = side == 1 ? quote.bid : quote.ask;
      bool stopped = side * (closing_side - stop_price) <= 0;
      bool timed_out = quote.time - entered >= MaxHoldHours * 3600;
      double price = closing_side - side * Pip;
      double pnl = side * (price - entry) * Units - Fee;
      double loss = MathMax(0.0, -pnl);
      if(!halted && (equity + pnl < 4850 || daily_losses + loss > 50))
      {
         halted = true;
         Record("float_halt", quote.time, side, price, pnl, quote.bid, quote.ask);
      }
      if(!stopped && !timed_out)
         return;
      equity += pnl;
      daily_losses += loss;
      halted = halted || loss > Reserve || loss > trade_cap || daily_losses > 50 || equity < 4850;
      Record(halted ? "close_halt" : "close", quote.time, side, price, pnl, quote.bid, quote.ask);
      side = 0;
      return;  // Never reuse the same tick for an entry.
   }
   if(halted)
      return;
   while(next_signal > 0 && quote.time - next_signal > 60 && !halted)
      LoadSignal();  // Expired signal, with no later fill.
   if(halted || next_signal == 0 || quote.time < next_signal)
      return;
   int direction = next_side;
   LoadSignal();
   if(halted)
      return;
   double price = direction == 1 ? quote.ask + Pip : quote.bid - Pip;
   double trigger = price - direction * 40 * Pip;
   double closing_side = direction == 1 ? quote.bid : quote.ask;
   trade_cap = MathMin(12.50, equity * 0.0025);
   if(RiskDay(quote.time + MaxHoldHours * 3600) != provider_day
      || MathMax(price, quote.ask) * Units > 1000 || direction * (closing_side - trigger) <= 0
      || Reserve > MathMin(trade_cap, MathMin(50 - daily_losses, equity - 4850)))
   {
      Record("rejected", quote.time, direction, price, 0, quote.bid, quote.ask);
      return;
   }
   if(!Record("open", quote.time, direction, price, 0, quote.bid, quote.ask))
      return;
   side = direction;
   entry = price;
   stop_price = trigger;
   entered = quote.time;
}

void OnDeinit(const int reason)
{
   if(ledger != INVALID_HANDLE)
   {
      if(side != 0)
         Record("unresolved", (datetime)(last_tick_ms / 1000), side, entry, 0, 0, 0);
      FileClose(ledger);
   }
   if(signals != INVALID_HANDLE)
      FileClose(signals);
}
