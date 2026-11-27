bool ReadClosedBars(const datetime last_open,const int count,MqlRates &bars[])
{
   if(CopyRates(_Symbol,PERIOD_M15,last_open,count,bars)!=count) return false;
   for(int i=0;i<count;i++)
      if(bars[i].time!=last_open-(count-i-1)*900) return false;
   return true;
}

bool PullbackSignal(const datetime boundary,bool &buy,double &close,double &stop)
{
   MqlRates bars[];
   if(!ReadClosedBars(boundary-900,7,bars)) return false;
   const MqlRates pullback=bars[5], signal=bars[6];
   const double origin=bars[0].close, impulse=bars[4].close;
   const bool long_setup=impulse>=origin+8*Pip-1e-10 &&
      pullback.close<impulse && pullback.close>origin && pullback.close<pullback.open &&
      signal.close>signal.open && signal.close>=pullback.high+0.5*Pip-1e-10;
   const bool short_setup=impulse<=origin-8*Pip+1e-10 &&
      pullback.close>impulse && pullback.close<origin && pullback.close>pullback.open &&
      signal.close<signal.open && signal.close<=pullback.low-0.5*Pip+1e-10;
   if(!long_setup && !short_setup) return false;
   buy=long_setup;
   close=signal.close;
   stop=PriceRound(buy?MathMin(pullback.low,signal.low)-Pip:MathMax(pullback.high,signal.high)+Pip);
   return true;
}

// A bar opening on the current hour is still forming.
bool SelectResearchSignal(const datetime boundary,const int london_minute,bool &buy,double &close,double &stop)
{
   if(!PullbackSignal(boundary,buy,close,stop)) return false;
   const datetime last_hour=boundary-boundary%3600-3600;
   MqlRates hours[];
   if(CopyRates(_Symbol,PERIOD_H1,last_hour,3,hours)!=3) return false;
   for(int i=0;i<3;i++)
      if(hours[i].time!=last_hour-(2-i)*3600) return false;
   const double first=hours[0].close, middle=hours[1].close, latest=hours[2].close;
   if(buy) return first<middle && middle<latest && latest-first>=10*Pip-1e-10;
   return first>middle && middle>latest && first-latest>=10*Pip-1e-10;
}
