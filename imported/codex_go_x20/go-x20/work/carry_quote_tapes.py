from collections import OrderedDict

import numpy as np

from replay_carry import FRESH, converted, with_prefix


class QuoteTapeCache:
    """Cache the joined executable marks before applying a trade's entry price."""

    def __init__(self, byte_limit=900_000_000):
        self.saved=OrderedDict()
        self.size=0
        self.byte_limit=byte_limit

    def __call__(self,quotes,fx,prior_quotes,prior_fx,left,right,begin,end,side,entry):
        key=(id(quotes),id(fx),id(prior_quotes),id(prior_fx),left,right,begin,end,side)
        if key in self.saved:
            block=self.saved.pop(key)
            self.saved[key]=block
        else:
            block=self.join(quotes,fx,prior_quotes,prior_fx,left,right,begin,end,side)
            available=block[0].nbytes
            if available<=self.byte_limit:
                while self.saved and self.size+available>self.byte_limit:
                    self.size-=self.saved.popitem(last=False)[1][0].nbytes
                self.saved[key]=block
                self.size+=available
        tape,gap,excluded=block
        return converted((tape[:,0]-entry)*side,tape[:,1],tape[:,2]),gap,excluded

    @staticmethod
    def join(quotes,fx,prior_quotes,prior_fx,left,right,begin,end,side):
        start_q=quotes.t[left:right]
        field="bid" if side>0 else "ask"
        raw_q=getattr(quotes,field)[left:right]
        qt,qv=with_prefix(start_q,raw_q,prior_quotes,field,begin)
        ft,fb=with_prefix(fx.t,fx.bid,prior_fx,"bid",begin)
        _,fa=with_prefix(fx.t,fx.ask,prior_fx,"ask",begin)
        a,b=np.searchsorted(fx.t,[begin,end])
        b=int(np.searchsorted(fx.t,end,side="right"))
        current_fx=fx.t[a:b]

        if len(ft):
            j=np.searchsorted(ft,start_q,side="right")-1
            take=(j>=0) & (start_q-ft[np.maximum(j,0)]<=FRESH)
            j=j[take]
            q_events=start_q[take]
            q_marks=np.column_stack((raw_q[take],fb[j],fa[j]))
        else:
            q_events=np.empty(0,dtype=np.int64)
            q_marks=np.empty((0,3),dtype=np.int32)

        if len(qt):
            j=np.searchsorted(qt,current_fx,side="right")-1
            take=(j>=0) & (current_fx-qt[np.maximum(j,0)]<=FRESH)
            f_events=current_fx[take]
            f_marks=np.column_stack((qv[j[take]],fx.bid[a:b][take],fx.ask[a:b][take]))
        else:
            f_events=np.empty(0,dtype=np.int64)
            f_marks=np.empty((0,3),dtype=np.int32)

        times=np.r_[q_events,f_events]
        order=np.argsort(times,kind="stable")
        gap=int(np.diff(times[order]).max()) if len(times)>1 else 0
        tape=np.r_[q_marks,f_marks][order]
        return tape,gap,len(start_q)+len(current_fx)-len(tape)

