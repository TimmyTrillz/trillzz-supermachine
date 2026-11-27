//+------------------------------------------------------------------+
//| TRILLZZ_RiskController.mqh                                       |
//| Pre-trade risk controller: pure calculations, NO order functions. |
//| Twin of src/fxlab/risk_controller.py (same test vectors).         |
//| USD-quoted pairs: pip = 0.0001, pip value/lot = contract*0.0001.  |
//+------------------------------------------------------------------+
#ifndef TRILLZZ_RISK_CONTROLLER
#define TRILLZZ_RISK_CONTROLLER

#define RC_OK                    0
#define RC_TRADE_DISABLED        1
#define RC_VOLUME_BELOW_MIN      2
#define RC_VOLUME_ABOVE_MAX      3
#define RC_VOLUME_STEP           4
#define RC_STOP_MISSING          5
#define RC_STOP_TOO_CLOSE        6
#define RC_RISK_PER_TRADE        7
#define RC_AGGREGATE_RISK        8
#define RC_DAILY_LIMIT           9
#define RC_OVERALL_LIMIT        10
#define RC_NOTIONAL_CAP         11
#define RC_MARGIN               12
#define RC_EPS                  1e-9

struct RCSpec   { double contract, vol_min, vol_max, vol_step, stops_level_pips, spread_pips, slip_pips, commission_usd; int basis_code; double leverage; int trade_enabled; };
struct RCState  { double open_planned_risk, open_notional, day_pnl, total_pnl, free_margin; };
struct RCLimits { double per_trade, aggregate, daily, overall, notional_cap; };

string RC_ReasonText(const int code)
  {
   switch(code)
     {
      case RC_OK: return "OK";
      case RC_TRADE_DISABLED: return "TRADE_DISABLED";
      case RC_VOLUME_BELOW_MIN: return "VOLUME_BELOW_MIN";
      case RC_VOLUME_ABOVE_MAX: return "VOLUME_ABOVE_MAX";
      case RC_VOLUME_STEP: return "VOLUME_STEP";
      case RC_STOP_MISSING: return "STOP_MISSING";
      case RC_STOP_TOO_CLOSE: return "STOP_TOO_CLOSE";
      case RC_RISK_PER_TRADE: return "RISK_PER_TRADE";
      case RC_AGGREGATE_RISK: return "AGGREGATE_RISK";
      case RC_DAILY_LIMIT: return "DAILY_LIMIT";
      case RC_OVERALL_LIMIT: return "OVERALL_LIMIT";
      case RC_NOTIONAL_CAP: return "NOTIONAL_CAP";
      case RC_MARGIN: return "MARGIN";
     }
   return "UNKNOWN";
  }

double RC_PipValuePerLot(const double contract) { return contract*0.0001; }

// basis_code: 0 none, 1 per side per lot, 2 round trip per lot (also open-only per lot)
double RC_CommissionRoundTrip(const double commission_usd,const int basis_code,const double lots)
  {
   if(basis_code==0) return 0.0;
   if(basis_code==1) return 2.0*commission_usd*lots;
   return commission_usd*lots;
  }

double RC_RoundTripCost(const double spread_pips,const double slip_pips_side,const double commission_usd,const int basis_code,const double contract,const double lots)
  {
   return (spread_pips+2.0*slip_pips_side)*RC_PipValuePerLot(contract)*lots+RC_CommissionRoundTrip(commission_usd,basis_code,lots);
  }

double RC_PlannedRisk(const double stop_pips,const double spread_pips,const double slip_pips_side,const double commission_usd,const int basis_code,const double contract,const double lots)
  {
   return stop_pips*RC_PipValuePerLot(contract)*lots+RC_RoundTripCost(spread_pips,slip_pips_side,commission_usd,basis_code,contract,lots);
  }

double RC_FloorToStep(const double lots,const double step) { return MathFloor(lots/step+1e-7)*step; }

double RC_MaxLotsForRisk(const double budget,const double stop_pips,const double spread_pips,const double slip_pips_side,const double commission_usd,const int basis_code,const double contract,const double vol_min,const double vol_step)
  {
   double per_lot=RC_PlannedRisk(stop_pips,spread_pips,slip_pips_side,commission_usd,basis_code,contract,1.0);
   double lots=RC_FloorToStep(budget/per_lot,vol_step);
   return (lots+RC_EPS>=vol_min) ? lots : 0.0;
  }

int RC_CheckOrder(const double lots,const double stop_pips,const double price,const RCSpec &s,const RCState &st,const RCLimits &lim,double &risk)
  {
   risk=0.0;
   if(s.trade_enabled==0) return RC_TRADE_DISABLED;
   if(lots+RC_EPS<s.vol_min) return RC_VOLUME_BELOW_MIN;
   if(lots>s.vol_max+RC_EPS) return RC_VOLUME_ABOVE_MAX;
   double k=lots/s.vol_step;
   if(MathAbs(k-MathRound(k))>1e-6) return RC_VOLUME_STEP;
   if(stop_pips<=0.0) return RC_STOP_MISSING;
   if(stop_pips+RC_EPS<s.stops_level_pips) return RC_STOP_TOO_CLOSE;
   risk=RC_PlannedRisk(stop_pips,s.spread_pips,s.slip_pips,s.commission_usd,s.basis_code,s.contract,lots);
   if(risk>lim.per_trade+RC_EPS) return RC_RISK_PER_TRADE;
   if(st.open_planned_risk+risk>lim.aggregate+RC_EPS) return RC_AGGREGATE_RISK;
   if(-st.day_pnl+risk>lim.daily+RC_EPS) return RC_DAILY_LIMIT;
   if(-st.total_pnl+risk>lim.overall+RC_EPS) return RC_OVERALL_LIMIT;
   double notional=s.contract*lots*price;
   if(st.open_notional+notional>lim.notional_cap+RC_EPS) return RC_NOTIONAL_CAP;
   if(notional/s.leverage>st.free_margin+RC_EPS) return RC_MARGIN;
   return RC_OK;
  }

double RC_GapFillLoss(const double stop_pips,const double gap_beyond_pips,const double spread_pips,const double slip_pips_side,const double commission_usd,const int basis_code,const double contract,const double lots)
  {
   return (stop_pips+gap_beyond_pips)*RC_PipValuePerLot(contract)*lots+RC_RoundTripCost(spread_pips,slip_pips_side,commission_usd,basis_code,contract,lots);
  }

// weekday 0=Monday..6=Sunday (note: MQL5 ENUM_DAY_OF_WEEK uses 0=Sunday; convert before calling)
int RC_SwapCharges(const int entry_weekday,const int nights,const int triple_weekday)
  {
   int n=0;
   for(int k=0;k<nights;k++)
     {
      int d=(entry_weekday+k)%7;
      if(d>=5) continue;
      n+=(d==triple_weekday)?3:1;
     }
   return n;
  }

#endif
