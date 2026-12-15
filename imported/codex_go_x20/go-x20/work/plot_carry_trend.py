import json
from datetime import date
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"work"/"vendor"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.dates import MonthLocator,DateFormatter

out=root/"outputs"
report=json.loads((out/"daily-fx-carry-trend-results.json").read_text())
dates=[date.fromisoformat(d) for c in report["original"]["cohorts"].values()
       for d in c["models"]["stress"]["daily"]]

def curve(case):
    previous=0
    values=[]
    for c in report[case]["cohorts"].values():
        m=c["models"]["stress"]
        values.extend(previous+x["equity_usd"] for x in m["daily"].values())
        previous+=m["net_usd"]
    return values

fig,(top,bottom)=plt.subplots(2,1,figsize=(10,6.7),sharex=True,gridspec_kw={"height_ratios":[2,1]})
fig.patch.set_facecolor("white")
fig.text(.11,.95,"A 50-day trend filter weakened the FX carry rotation",
         fontsize=18,weight="bold",color="#17323e")
fig.text(.11,.903,"AUD/JPY and GBP/JPY  |  Same 2026 quotes and verified swaps  |  Stressed execution",
         fontsize=10,color="#405963")
a,b=curve("original"),curve("trend")
top.plot(dates,a,color="#126b78",lw=2,label="Original carry rotation")
top.plot(dates,b,color="#a7482b",lw=2,ls="--",label="Carry with 50-day filter")
top.legend(loc="upper left",frameon=False,fontsize=9)
top.set_ylabel("Equity P&L (USD)")
bottom.plot(dates,[y-x for x,y in zip(a,b)],color="#4e6288",lw=1.9)
bottom.set_ylabel("Filter minus original\n(USD)")
for ax in (top,bottom):
    ax.axhline(0,color="#85979f",lw=.9)
    ax.axvline(date(2026,6,1),color="#9bacb4",ls=":",lw=1)
    ax.grid(axis="y",alpha=.21)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#bccad0")
    ax.tick_params(axis="both",length=0,labelcolor="#405963",pad=7)
bottom.xaxis.set_major_locator(MonthLocator())
bottom.xaxis.set_major_formatter(DateFormatter("%b"))
bottom.set_xlim(date(2025,12,29),date(2026,11,3))
fig.subplots_adjust(left=.11,right=.97,top=.834,bottom=.13,hspace=.28)
fig.text(.11,.042,"NY-close equity shown. Each cohort starts flat. Dotted vertical line marks the June evaluation split.",
         fontsize=8.8,color="#405963")
fig.savefig(out/"daily-fx-carry-trend.png",dpi=160,facecolor="white")

