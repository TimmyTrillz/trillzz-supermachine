//+------------------------------------------------------------------+
//| TRILLZZ_RiskV6.mqh - ACCOUNT_C v6 (OPUS_100, sealed 313f5d6c).     |
//| v5 engine with position cap 6 and danger total 2.8% of initial.    |
//| Mirrors risk_policy.py::make_v6 / check_entry_v6. One instance is  |
//| shared by ALL strategy modules on the account (one danger total).  |
//+------------------------------------------------------------------+
#ifndef TRILLZZ_RISKV6_MQH
#define TRILLZZ_RISKV6_MQH
#include "TRILLZZ_RiskV5.mqh"

void RV6MakePolicy(RV4Policy &p,const double initial_balance)
  {
   RV4MakePolicy(p,initial_balance);
   p.danger_total=NormalizeDouble(0.028*initial_balance,2);
   p.max_open_plus_pending=6;
  }

int RV6CheckEntry(const RV4Policy &p,const RV4State &s,const double stop_pips,const double cost_pips,
                  const double pipval_per001,const double notional_per001,const bool slow,const bool funded,
                  const bool has_stop,const bool has_max_hold,const int server_hour,double &lots)
  {
   return RV5CheckEntry(p,s,stop_pips,cost_pips,pipval_per001,notional_per001,slow,funded,has_stop,has_max_hold,server_hour,lots);
  }
#endif
