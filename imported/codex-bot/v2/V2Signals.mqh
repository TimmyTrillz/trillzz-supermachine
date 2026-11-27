enum ResearchSignal { TrendPullback, FailedBreakout };
input ResearchSignal Candidate=TrendPullback;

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

bool ReversalSignal(const datetime boundary,const int london_minute,bool &buy,double &close,double &stop)
{
   const datetime range_open=boundary-(london_minute-480)*60;
   MqlRates range[], bars[];
   if(!ReadClosedBars(range_open+900,2,range) || !ReadClosedBars(boundary-900,2,bars)) return false;
   const double high=MathMax(range[0].high,range[1].high), low=MathMin(range[0].low,range[1].low);
   if(high-low<8*Pip-1e-10 || high-low>30*Pip+1e-10) return false;
   const MqlRates signal=bars[1];
   if(bars[0].close<low || bars[0].close>high ||
      signal.close<low+0.5*Pip-1e-10 || signal.close>high-0.5*Pip+1e-10) return false;
   const bool long_setup=signal.low<=low-Pip+1e-10 && signal.high<=high;
   const bool short_setup=signal.high>=high+Pip-1e-10 && signal.low>=low;
   if(!long_setup && !short_setup) return false;
   buy=long_setup;
   close=signal.close;
   stop=PriceRound(buy?signal.low-Pip:signal.high+Pip);
   return true;
}

bool SelectResearchSignal(const datetime boundary,const int london_minute,bool &buy,double &close,double &stop)
{
   if(Candidate==TrendPullback) return PullbackSignal(boundary,buy,close,stop);
   return ReversalSignal(boundary,london_minute,buy,close,stop);
}
