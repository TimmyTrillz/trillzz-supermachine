bool SelectResearchSignal(const datetime boundary,const int london_minute,bool &buy,double &close,double &stop)
{
   MqlRates bars[];
   if(CopyRates(_Symbol,PERIOD_M15,boundary-900,5,bars)!=5) return false;
   for(int i=0;i<5;i++)
      if(bars[i].time!=boundary-(5-i)*900) return false;

   // Work in broker points for exact boundary comparisons.
   long top=0, bottom=LONG_MAX;
   for(int i=0;i<4;i++)
   {
      top=MathMax(top,(long)MathRound(bars[i].high/_Point));
      bottom=MathMin(bottom,(long)MathRound(bars[i].low/_Point));
   }
   const long pip=(long)MathRound(Pip/_Point);
   const long width=top-bottom;
   if(width<6*pip || width>12*pip) return false;
   const long opened=(long)MathRound(bars[4].open/_Point);
   const long settled=(long)MathRound(bars[4].close/_Point);
   const long range=(long)MathRound(bars[4].high/_Point)-(long)MathRound(bars[4].low/_Point);
   if(4*range<3*width || 5*MathAbs(settled-opened)<3*range) return false;

   const bool long_signal=settled>opened && settled>=top+pip;
   const bool short_signal=settled<opened && settled<=bottom-pip;
   if(!long_signal && !short_signal) return false;
   buy=long_signal;
   close=bars[4].close;
   const double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   const double level=((top+bottom)*0.5+(buy?-pip:pip))*_Point/tick;
   stop=NormalizeDouble((buy?MathFloor(level+1e-7):MathCeil(level-1e-7))*tick,_Digits);
   return true;
}
