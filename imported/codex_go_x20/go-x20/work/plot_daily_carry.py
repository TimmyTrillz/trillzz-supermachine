import json
from datetime import date
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"work"/"vendor"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.dates import MonthLocator, DateFormatter

out=root/"outputs"
r=json.loads((out/"daily-fx-carry-results.json").read_text())
dates=[date.fromisoformat(d) for c in r["cohorts"].values() for d in c["models"]["stress"]["daily"]]
def equity(mode):
    offset=0.0
    curve=[]
    for cohort in r["cohorts"].values():
        m=cohort["models"][mode]
        curve.extend(offset+x["equity_usd"] for x in m["daily"].values())
        offset+=m["net_usd"]
    return curve

fig,ax=plt.subplots(figsize=(10,5.6))
fig.patch.set_facecolor("white")
fig.text(.11,.95,"Daily yen-funded FX carry",fontsize=20,weight="bold",color="#17323e")
fig.text(.11,.898,"AUD/JPY and GBP/JPY rotation  |  January–October 2026  |  1,000 base units",
         fontsize=10.5,color="#405963")
stress, no_swap=equity("stress"),equity("stress_no_swap")
ax.plot(dates,stress,lw=2.2,color="#126b78",label="Net equity, stressed execution")
ax.plot(dates,no_swap,lw=1.8,color="#994a33",ls="--",label="Same execution, without swap")
ax.plot(dates,[x-y for x,y in zip(stress,no_swap)],lw=1.7,color="#62778a",ls=":",
        label="Cumulative verified financing")
ax.axhline(0,color="#8d9ca2",lw=.8)
ax.axvline(date(2026,6,1),color="#abbcc4",ls=":",lw=1.2)
ax.set_ylabel("Equity P&L (USD)",fontsize=10)
ax.spines[["top","right","left"]].set_visible(False)
ax.spines["bottom"].set_color("#b8c7ce")
ax.tick_params(axis="both",length=0,labelcolor="#405963",pad=7)
ax.grid(axis="y",alpha=.22)
ax.xaxis.set_major_locator(MonthLocator())
ax.xaxis.set_major_formatter(DateFormatter("%b"))
ax.set_xlim(date(2025,12,29),date(2026,11,2))
ax.legend(loc="upper left",frameon=False,fontsize=9)
fig.subplots_adjust(left=.11,right=.97,top=.83,bottom=.15)
dd=r["full"]["stress"]["max_drawdown_usd"]
fig.text(.11,.039,f"NY-close equity shown. Stressed maximum drawdown across recorded matched quotes was USD {dd:,.2f}.",
         fontsize=9,color="#405963")
fig.savefig(out/"daily-fx-carry.png",dpi=160,facecolor="white")

