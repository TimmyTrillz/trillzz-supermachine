#property strict
#property description "Report the chart symbol's contract, minimum lot, sessions, and rollover settings."

bool PositiveNumber(const double value)
{
   return MathIsValidNumber(value) && value > 0;
}

void OnStart()
{
   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote) || quote.time_msc <= 0 ||
      !PositiveNumber(quote.bid) || !PositiveNumber(quote.ask) || quote.ask < quote.bid)
   {
      Print("Research symbol inspection needs a valid chart quote.");
      return;
   }

   const double size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   const double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   const double min_lot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   const double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   const double max_lot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   const string account_currency = AccountInfoString(ACCOUNT_CURRENCY);
   const string base_currency = SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE);
   const string profit_currency = SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT);
   const string margin_currency = SymbolInfoString(_Symbol, SYMBOL_CURRENCY_MARGIN);
   if(!PositiveNumber(size) || !PositiveNumber(tick) || !PositiveNumber(min_lot) ||
      !PositiveNumber(step) || !PositiveNumber(max_lot) || max_lot < min_lot ||
      tick >= quote.bid || account_currency == "" || base_currency == "" ||
      profit_currency == "" || margin_currency == "")
   {
      Print("Research symbol inspection found incomplete contract terms.");
      return;
   }

   double buy_gain, buy_loss, sell_gain, sell_loss, buy_margin, sell_margin;
   ResetLastError();
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, min_lot, quote.ask, quote.ask + tick, buy_gain) ||
      !OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, min_lot, quote.ask, quote.ask - tick, buy_loss) ||
      !OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, min_lot, quote.bid, quote.bid - tick, sell_gain) ||
      !OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, min_lot, quote.bid, quote.bid + tick, sell_loss) ||
      !OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, min_lot, quote.ask, buy_margin) ||
      !OrderCalcMargin(ORDER_TYPE_SELL, _Symbol, min_lot, quote.bid, sell_margin))
   {
      PrintFormat("Research symbol calculation failed. MT5 error %d.", GetLastError());
      return;
   }

   PrintFormat("Research symbol %s quote time_msc=%I64d bid=%.10f ask=%.10f",
               _Symbol, quote.time_msc, quote.bid, quote.ask);
   PrintFormat("Currencies account=%s base=%s profit=%s margin=%s",
               account_currency, base_currency, profit_currency, margin_currency);
   PrintFormat("Contract units_per_lot=%.8f tick_size=%.10f min_lot=%.8f lot_step=%.8f max_lot=%.8f",
               size, tick, min_lot, step, max_lot);
   PrintFormat("Reported tick values per lot gain=%.10f loss=%.10f",
               SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_PROFIT),
               SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS));
   PrintFormat("Minimum lot in %s buy_tick_gain=%.10f buy_tick_loss=%.10f sell_tick_gain=%.10f sell_tick_loss=%.10f buy_margin=%.10f sell_margin=%.10f",
               account_currency, buy_gain, buy_loss, sell_gain, sell_loss, buy_margin, sell_margin);

   const ENUM_ACCOUNT_TRADE_MODE account_mode = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   const ENUM_SYMBOL_SWAP_MODE swap_mode = (ENUM_SYMBOL_SWAP_MODE)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_MODE);
   const ENUM_DAY_OF_WEEK triple_day = (ENUM_DAY_OF_WEEK)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_ROLLOVER3DAYS);
   PrintFormat("Server name=%s account_mode=%s server_estimate=%s last_quote_clock=%s utc=%s",
               AccountInfoString(ACCOUNT_SERVER), EnumToString(account_mode),
               TimeToString(TimeTradeServer(), TIME_DATE|TIME_SECONDS),
               TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS),
               TimeToString(TimeGMT(), TIME_DATE|TIME_SECONDS));
   PrintFormat("Swap mode=%s long=%.10f short=%.10f triple_day=%s",
               EnumToString(swap_mode), SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG),
               SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT), EnumToString(triple_day));

   const ENUM_SYMBOL_INFO_DOUBLE swap_multipliers[] = {
      SYMBOL_SWAP_SUNDAY, SYMBOL_SWAP_MONDAY, SYMBOL_SWAP_TUESDAY,
      SYMBOL_SWAP_WEDNESDAY, SYMBOL_SWAP_THURSDAY, SYMBOL_SWAP_FRIDAY, SYMBOL_SWAP_SATURDAY
   };
   for(int day = SUNDAY; day <= SATURDAY; day++)
   {
      const ENUM_DAY_OF_WEEK weekday = (ENUM_DAY_OF_WEEK)day;
      const string day_name = EnumToString(weekday);
      PrintFormat("Swap multiplier from %s: %.2f", day_name,
                  SymbolInfoDouble(_Symbol, swap_multipliers[day]));
      datetime from, to;
      for(uint session = 0; SymbolInfoSessionTrade(_Symbol, weekday, session, from, to); session++)
         PrintFormat("Trade session %s %u start_seconds=%I64d end_seconds=%I64d",
                     day_name, session, (long)from, (long)to);
      for(uint session = 0; SymbolInfoSessionQuote(_Symbol, weekday, session, from, to); session++)
         PrintFormat("Quote session %s %u start_seconds=%I64d end_seconds=%I64d",
                     day_name, session, (long)from, (long)to);
   }
}
