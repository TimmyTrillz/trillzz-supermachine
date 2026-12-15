#ifndef TJ_RISK_GATE_MQH
#define TJ_RISK_GATE_MQH

// Monetary inputs are integer cents in the account currency. Convert loss
// estimates upward and available equity/balance downward before calling.
enum TjRiskDecision
  {
   TJ_RISK_ALLOW,
   TJ_RISK_INVALID_INPUT,
   TJ_RISK_UNRECONCILED,
   TJ_RISK_DUPLICATE,
   TJ_RISK_QUOTE,
   TJ_RISK_DRAWDOWN,
   TJ_RISK_EXPOSURE
  };

struct TjRiskLimits
  {
   long initial_balance;
   long daily_loss;
   long maximum_loss;
   long safety_buffer;
   long portfolio_cap;
   long group_cap;
   long max_quote_age_ms;
   double max_spread;
  };

struct TjRiskSnapshot
  {
   long balance;
   long equity;
   long opening_balance;
   long open_and_pending_risk;
   long correlated_group_risk;
   int  server_day;
   int  reconciled_day;
   bool connected;
   bool reconciled;
   bool intent_already_reserved;
   long now_ms;
   long quote_ms;
   double bid;
   double ask;
  };

bool TjValidServerDay(const int day)
  {
   const int year=day/10000;
   const int month=(day/100)%100;
   const int date=day%100;
   if(year<1970 || year>9999 || month<1 || month>12 || date<1)
      return false;
   int days[12]={31,28,31,30,31,30,31,31,30,31,30,31};
   if(month==2 && year%4==0 && (year%100!=0 || year%400==0))
      days[1]=29;
   return date<=days[month-1];
  }

// Existing risk is incremental downside from current marks, including pending
// orders. Proposed risk includes stop loss, fees, swap and a slippage reserve.
// The caller must serialize reconciliation, reservation and order submission.
TjRiskDecision TjEvaluateRisk(const TjRiskLimits &limits,
                              const TjRiskSnapshot &snapshot,
                              const long proposed_risk)
  {
   const long bound=1000000000000;
   if(limits.initial_balance<=0 || limits.initial_balance>bound ||
      limits.maximum_loss<=0 || limits.maximum_loss>=limits.initial_balance ||
      limits.daily_loss<=0 || limits.daily_loss>limits.maximum_loss ||
      limits.safety_buffer<0 || limits.safety_buffer>=limits.daily_loss ||
      limits.portfolio_cap<=0 || limits.portfolio_cap>bound ||
      limits.group_cap<=0 || limits.group_cap>limits.portfolio_cap ||
      limits.max_quote_age_ms<=0 || !MathIsValidNumber(limits.max_spread) ||
      limits.max_spread<0 || proposed_risk<=0 || proposed_risk>bound ||
      snapshot.balance<0 || snapshot.balance>bound ||
      snapshot.equity<0 || snapshot.equity>bound ||
      snapshot.opening_balance<=0 || snapshot.opening_balance>bound ||
      snapshot.open_and_pending_risk<0 || snapshot.open_and_pending_risk>bound ||
      snapshot.correlated_group_risk<0 ||
      snapshot.correlated_group_risk>snapshot.open_and_pending_risk)
      return TJ_RISK_INVALID_INPUT;

   if(!snapshot.connected || !snapshot.reconciled ||
      !TjValidServerDay(snapshot.server_day) ||
      snapshot.server_day!=snapshot.reconciled_day)
      return TJ_RISK_UNRECONCILED;
   if(snapshot.intent_already_reserved)
      return TJ_RISK_DUPLICATE;

   if(!MathIsValidNumber(snapshot.bid) || !MathIsValidNumber(snapshot.ask) ||
      snapshot.bid<=0 || snapshot.ask<snapshot.bid ||
      snapshot.ask-snapshot.bid>limits.max_spread ||
      snapshot.quote_ms<=0 || snapshot.now_ms<snapshot.quote_ms ||
      snapshot.now_ms-snapshot.quote_ms>limits.max_quote_age_ms)
      return TJ_RISK_QUOTE;

   const long daily_floor=snapshot.opening_balance-limits.daily_loss;
   const long absolute_floor=limits.initial_balance-limits.maximum_loss;
   const long protected_floor=(daily_floor>absolute_floor ? daily_floor : absolute_floor)
                              +limits.safety_buffer;
   const long marked_capital=(snapshot.balance<snapshot.equity ? snapshot.balance : snapshot.equity);
   const long portfolio_risk=snapshot.open_and_pending_risk+proposed_risk;
   if(marked_capital-portfolio_risk<=protected_floor)
      return TJ_RISK_DRAWDOWN;
   if(portfolio_risk>limits.portfolio_cap ||
      snapshot.correlated_group_risk+proposed_risk>limits.group_cap)
      return TJ_RISK_EXPOSURE;

   return TJ_RISK_ALLOW;
  }

#endif
