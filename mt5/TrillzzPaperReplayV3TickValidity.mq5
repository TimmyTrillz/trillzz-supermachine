// V3 tester-only replay. Separate quote validity from price-change flags.
// No trade/order interface. Preserves original V2Parity source and risk limits.
#property strict
#property version "3.00"
#property tester_file "trillzz_signals.csv"

input bool EnablePaperReplay = false;
input string SignalFile = "trillzz_signals.csv";
input string PaperLedger = "trillzz_v3_virtual_ledger.csv";
input int MaxHoldHours = 12;
input string TickTape = "trillzz_v3_full_ticks.csv";
input bool ConfirmProvisionalTesterClock = false;

const double Pip = 0.0001;
const double Units = 1000.0;
const double Fee = 0.10;
const double Reserve = 6.20;

int signals = INVALID_HANDLE;
int ledger = INVALID_HANDLE;
int tape = INVALID_HANDLE;
datetime next_signal = 0;
datetime last_signal = 0;
datetime entered = 0;
long provider_day = -1;
long last_tick_ms = 0;
long last_bid_change_ms = 0; // Diagnostics ONLY; not a quote-validity gate.
long last_ask_change_ms = 0; // Diagnostics ONLY; not a quote-validity gate.
long max_observed_source_gap_ms = 0;
long valid_quotes_with_old_change_flag = 0;
long invalid_quote_callbacks = 0;
long backward_clock_callbacks = 0;
long repeated_quality_warnings_suppressed = 0;
bool quality_fault_recorded = false;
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
   if(!MathIsValidNumber(raw_stamp) || raw_stamp <= 0
      || raw_stamp != MathFloor(raw_stamp)
      || (raw_side != 1 && raw_side != -1)
      || (datetime)raw_stamp <= last_signal)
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
   bool written = FileWrite(ledger, kind, (long)stamp, direction, price, pnl,
                            equity, daily_losses, bid, ask) > 0;
   FileFlush(ledger);
   if(!written || GetLastError() != 0)
   {
      halted = true;
      Print("TRILLZZ V3 paper ledger I/O failure; all new virtual entries disabled");
      return false;
   }
   return true;
}

void QualityFault(const string kind, const datetime now, const double bid, const double ask)
{
   halted = true; // Irreversible across risk-day boundaries.
   if(!quality_fault_recorded)
   {
      quality_fault_recorded = true;
      Record(kind, now, side, 0, 0, bid, ask);
   }
   else
      repeated_quality_warnings_suppressed++;
   // When exposure exists, its virtual P/L is UNKNOWN on this callback.
   // Retain the position and implicit Reserve; never manufacture a settlement.
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || !EnablePaperReplay
      || !ConfirmProvisionalTesterClock || MaxHoldHours < 1 || MaxHoldHours > 12)
      return INIT_FAILED;
   if(SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE) != "AUD"
      || SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT) != "USD"
      || SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE) != 100000.0
      || MathAbs(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN) - 0.01) > 1e-9
      || SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX) < 0.01
      || SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP) <= 0)
      return INIT_FAILED;
   if(FileIsExist(PaperLedger) || FileIsExist(TickTape) || SignalFile == PaperLedger
      || SignalFile == TickTape || PaperLedger == TickTape)
      return INIT_FAILED;
   signals = FileOpen(SignalFile, FILE_READ | FILE_CSV | FILE_ANSI, ';');
   if(signals == INVALID_HANDLE)
      return INIT_FAILED;
   ledger = FileOpen(PaperLedger, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(ledger == INVALID_HANDLE)
      return INIT_FAILED;
   if(FileWrite(ledger, "event", "tester_time", "direction", "price",
                "pnl_usd", "equity_usd", "gross_daily_loss", "bid", "ask") == 0)
      return INIT_FAILED;
   tape = FileOpen(TickTape, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(tape == INVALID_HANDLE
      || FileWrite(tape, "time_ms", "bid", "ask", "bid_update",
                   "ask_update", "available") == 0)
      return INIT_FAILED;
   LoadSignal();
   return halted ? INIT_FAILED : INIT_SUCCEEDED;
}

void OnTick()
{
   MqlTick quote;
   bool available = SymbolInfoTick(_Symbol, quote);
   long stamp = available ? quote.time_msc : last_tick_ms;
   double bid = available ? quote.bid : 0;
   double ask = available ? quote.ask : 0;
   bool bid_changed = available && ((quote.flags & TICK_FLAG_BID) != 0);
   bool ask_changed = available && ((quote.flags & TICK_FLAG_ASK) != 0);

   ResetLastError();
   bool captured = FileWrite(tape, stamp, bid, ask, (int)bid_changed,
                             (int)ask_changed, (int)available) > 0;
   FileFlush(tape);
   if(!captured || GetLastError() != 0)
   {
      halted = true;
      Print("TRILLZZ V3 tick-capture I/O failure; exposure reconciliation unknown");
      return;
   }

   if(available && stamp < last_tick_ms)
   {
      backward_clock_callbacks++;
      QualityFault("clock_halt", (datetime)(stamp/1000), bid, ask);
      return;
   }
   if(available)
   {
      if(last_tick_ms > 0 && stamp - last_tick_ms > max_observed_source_gap_ms)
         max_observed_source_gap_ms = stamp - last_tick_ms;
      last_tick_ms = stamp;
   }

   // Quote validity is based on the actual snapshot, NOT whether both prices
   // happened to change in the past two seconds. Tick flags are diagnostic.
   bool valid = available && stamp > 0 && MathIsValidNumber(bid)
                && MathIsValidNumber(ask) && bid > 0 && ask > bid;
   if(!valid)
   {
      invalid_quote_callbacks++;
      last_bid_change_ms = 0;
      last_ask_change_ms = 0;
      QualityFault("quote_halt", (datetime)(stamp/1000), bid, ask);
      return;
   }
   if(bid_changed)
      last_bid_change_ms = stamp;
   if(ask_changed)
      last_ask_change_ms = stamp;
   if((last_bid_change_ms > 0 && stamp - last_bid_change_ms > 2000)
      || (last_ask_change_ms > 0 && stamp - last_ask_change_ms > 2000))
      valid_quotes_with_old_change_flag++;

   long day = RiskDay(quote.time);
   if(day != provider_day)
   {
      if(provider_day != -1 && day < provider_day)
      {
         backward_clock_callbacks++;
         QualityFault("clock_halt", quote.time, bid, ask);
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
      halted = halted || loss > Reserve || loss > trade_cap
               || daily_losses > 50 || equity < 4850;
      Record(halted ? "close_halt" : "close", quote.time, side, price, pnl, quote.bid, quote.ask);
      side = 0;
      return;
   }
   if(halted)
      return;

   while(next_signal > 0 && quote.time - next_signal > 60 && !halted)
      LoadSignal();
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
      || MathMax(price, quote.ask) * Units > 1000
      || direction * (closing_side - trigger) <= 0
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
   if(tape != INVALID_HANDLE)
      FileClose(tape);
   Print("TRILLZZ_V3_QUALITY invalid_quote_callbacks=", invalid_quote_callbacks,
         " backward_clock_callbacks=", backward_clock_callbacks,
         " repeated_fault_warnings_suppressed=", repeated_quality_warnings_suppressed,
         " valid_quotes_with_old_change_flag=", valid_quotes_with_old_change_flag,
         " max_observed_source_gap_ms=", max_observed_source_gap_ms,
         " quality_fault_recorded=", (int)quality_fault_recorded,
         " halted=", (int)halted,
         " exposure_open=", (int)(side != 0),
         " pending_virtual_reserve_usd=", side != 0 ? Reserve : 0.0);
   // A gap in *source tick timestamps* is not a measured live feed heartbeat.
   // The tester cannot independently measure absence of incoming wall-clock ticks.
}
