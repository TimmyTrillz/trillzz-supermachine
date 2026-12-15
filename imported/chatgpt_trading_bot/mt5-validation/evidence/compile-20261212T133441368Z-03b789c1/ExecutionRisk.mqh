#ifndef TJ_EXECUTION_RISK_MQH
#define TJ_EXECUTION_RISK_MQH

struct TjStopRiskPrices
  {
   double entry;
   double exit;
  };

// Slippage allowance is expressed in price units and is applied at both fills.
// A buy enters at ask and exits at bid. A sell enters at bid and exits at ask.
bool TjMarketStopPrices(const ENUM_ORDER_TYPE side,const MqlTick &quote,
                        const double stop,const double slippage,TjStopRiskPrices &prices)
  {
   prices.entry=0;
   prices.exit=0;
   if(!MathIsValidNumber(quote.bid) || !MathIsValidNumber(quote.ask) ||
      !MathIsValidNumber(stop) || !MathIsValidNumber(slippage) ||
      quote.bid<=0 || quote.ask<quote.bid || stop<=0 || slippage<0)
      return false;

   if(side==ORDER_TYPE_BUY && stop<quote.bid)
     {
      prices.entry=quote.ask+slippage;
      prices.exit=stop-slippage;
     }
   else if(side==ORDER_TYPE_SELL && stop>quote.ask)
     {
      prices.entry=quote.bid-slippage;
      prices.exit=stop+slippage;
     }
   else
      return false;

   return MathIsValidNumber(prices.entry) && MathIsValidNumber(prices.exit) &&
          prices.entry>0 && prices.exit>0;
  }

bool TjStopLossInCents(const double stop_profit,const double round_trip_commission,
                       const double swap_reserve,long &loss_cents)
  {
   loss_cents=0;
   if(!MathIsValidNumber(stop_profit) || !MathIsValidNumber(round_trip_commission) ||
      !MathIsValidNumber(swap_reserve) || stop_profit>=0 ||
      round_trip_commission<0 || swap_reserve<0)
      return false;
   const double cents=MathCeil((-stop_profit+round_trip_commission+swap_reserve)*100.0);
   if(!MathIsValidNumber(cents) || cents<=0 || cents>1000000000000.0)
      return false;
   loss_cents=(long)cents;
   return true;
  }

// Uses the terminal's account-currency valuation. The caller supplies a fresh
// tick, a broker-valid volume, commission, and the swap reserve for the plan.
bool TjEstimateMarketStop(const string symbol,const ENUM_ORDER_TYPE side,
                          const MqlTick &quote,const double volume,const double stop,
                          const double slippage,const double round_trip_commission,
                          const double swap_reserve,long &loss_cents)
  {
   loss_cents=0;
   TjStopRiskPrices prices={};
   double profit=0;
   if(symbol=="" || !MathIsValidNumber(volume) || volume<=0 ||
      !TjMarketStopPrices(side,quote,stop,slippage,prices) ||
      !OrderCalcProfit(side,symbol,volume,prices.entry,prices.exit,profit))
      return false;
   return TjStopLossInCents(profit,round_trip_commission,swap_reserve,loss_cents);
  }

#endif
