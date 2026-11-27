//+------------------------------------------------------------------+
//| TRILLZZ_CVM_Signal.mqh - the sealed CVM selection rule (OPUS_100,  |
//| pre-registration 99d60a5a + RA1). Pure function, mirrors           |
//| outputs/code/cvm_long_run.py::select exactly (same operation order)|
//| Currencies (fixed order): AUD,NZD,GBP,JPY,CHF,CAD,EUR. -999 = n/a. |
//+------------------------------------------------------------------+
#ifndef TRILLZZ_CVM_SIGNAL_MQH
#define TRILLZZ_CVM_SIGNAL_MQH
#define CVM_NC 7
#define CVM_MISS -999.0

string CVM_CUR[CVM_NC]  ={"AUD","NZD","GBP","JPY","CHF","CAD","EUR"};
string CVM_PAIR[CVM_NC] ={"AUDUSD","NZDUSD","GBPUSD","USDJPY","USDCHF","USDCAD","EURUSD"};

struct CVMInputs
  {
   double S[CVM_NC], S12[CVM_NC], S60[CVM_NC], rate[CVM_NC], cpi[CVM_NC], cpi60[CVM_NC];   // S = USD per 1 foreign unit, month-end
   double usd_rate, usd_cpi, usd_cpi60;
  };

bool CVMHas(const double v) { return v!=CVM_MISS; }

// scaled average ranks in [-1,1] over currencies with has[i]; returns false if fewer than 2
bool CVMScaledRanks(const double &val[],const bool &has[],double &out[],bool &got[])
  {
   int idx[CVM_NC]; int n=0;
   for(int i=0;i<CVM_NC;i++) { got[i]=false; out[i]=0.0; if(has[i]) idx[n++]=i; }
   if(n<2) return false;
   for(int a=1;a<n;a++) { int t=idx[a]; int b=a-1; while(b>=0 && val[idx[b]]>val[t]) { idx[b+1]=idx[b]; b--; } idx[b+1]=t; }   // stable ascending
   int i=0;
   while(i<n)
     {
      int j=i;
      while(j+1<n && val[idx[j+1]]==val[idx[i]]) j++;
      double avg=(i+j)/2.0+1;
      for(int t=i;t<=j;t++) { out[idx[t]]=(avg-(n+1)/2.0)/((n-1)/2.0); got[idx[t]]=true; }
      i=j+1;
     }
   return true;
  }

// returns number selected (<=npos); sel_cur[] = currency index, sel_dir[] = +1 long foreign / -1 short foreign
int CVMSelect(const CVMInputs &x,const int npos,int &sel_cur[],int &sel_dir[],double &score[],bool &eligible[])
  {
   double carry[CVM_NC], mom[CVM_NC], value[CVM_NC]; bool hc[CVM_NC], hm[CVM_NC], hv[CVM_NC];
   for(int i=0;i<CVM_NC;i++)
     {
      hc[i]=false; hm[i]=false; hv[i]=false; carry[i]=0; mom[i]=0; value[i]=0;
      if(!CVMHas(x.S[i])) continue;
      if(CVMHas(x.rate[i]) && CVMHas(x.usd_rate)) { carry[i]=x.rate[i]-x.usd_rate; hc[i]=true; }
      if(CVMHas(x.S12[i]) && x.S12[i]!=0) { mom[i]=MathLog(x.S[i]/x.S12[i]); hm[i]=true; }
      if(CVMHas(x.S60[i]) && x.S60[i]!=0 && CVMHas(x.cpi[i]) && x.cpi[i]!=0 && CVMHas(x.usd_cpi) && x.usd_cpi!=0
         && CVMHas(x.cpi60[i]) && x.cpi60[i]!=0 && CVMHas(x.usd_cpi60) && x.usd_cpi60!=0)
        {
         double q=x.S[i]*x.cpi[i]/x.usd_cpi, q0=x.S60[i]*x.cpi60[i]/x.usd_cpi60;
         value[i]=-MathLog(q/q0); hv[i]=true;
        }
     }
   double rc[CVM_NC], rm[CVM_NC], rv[CVM_NC]; bool gc[CVM_NC], gm[CVM_NC], gv[CVM_NC];
   CVMScaledRanks(carry,hc,rc,gc); CVMScaledRanks(mom,hm,rm,gm); CVMScaledRanks(value,hv,rv,gv);
   int cand[CVM_NC]; int nc=0;
   for(int i=0;i<CVM_NC;i++)
     {
      eligible[i]=false; score[i]=0.0;
      if(!CVMHas(x.S[i])) continue;
      double s=0.0; int k=0;
      if(gc[i]) { s+=rc[i]; k++; }
      if(gm[i]) { s+=rm[i]; k++; }
      if(gv[i]) { s+=rv[i]; k++; }
      if(k>=2) { score[i]=s/k; eligible[i]=true; if(score[i]!=0) cand[nc++]=i; }
     }
   // sort by -|score|, then list order (stable insertion sort)
   for(int a=1;a<nc;a++) { int t=cand[a]; int b=a-1; while(b>=0 && MathAbs(score[cand[b]])<MathAbs(score[t])) { cand[b+1]=cand[b]; b--; } cand[b+1]=t; }
   int m=MathMin(npos,nc);
   for(int j=0;j<m;j++) { sel_cur[j]=cand[j]; sel_dir[j]=(score[cand[j]]>0 ? 1 : -1); }
   return m;
  }
#endif
