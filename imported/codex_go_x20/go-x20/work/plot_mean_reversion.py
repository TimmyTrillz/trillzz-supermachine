import json
from datetime import date
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"work"/"vendor"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.dates import MonthLocator, DateFormatter

out = root/"outputs"
result = json.loads((out/"daily-fx-mean-reversion-results.json").read_text())
fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
fig.patch.set_facecolor("white")
fig.text(.115,.953,"Daily FX mean reversion",fontsize=19,weight="bold",color="#18303d")
fig.text(.115,.911,"USD/CHF and USD/CAD  |  January–October 2026  |  NY-close daily signals",
         fontsize=10.5,color="#405863")
names = {"USDCHF":"USD/CHF", "USDCAD":"USD/CAD"}
for ax,(symbol,row) in zip(axes,result["symbols"].items()):
    for model,label,color,style in [
        ("spread_only","Spread only","#84949c",":"),
        ("base","Base costs","#137480","-"),
        ("stress","Stressed costs","#aa4a2a","--"),
    ]:
        dates, equity = [], []
        offset = 0
        for cohort in row["cohorts"].values():
            values = cohort["models"][model]
            dates.extend(date.fromisoformat(d) for d in values["daily"])
            equity.extend(offset+d["equity_pips"] for d in values["daily"].values())
            offset += values["net_pips"]
        ax.plot(dates,equity,color=color,ls=style,lw=1.8,label=label)
    stressed = row["full"]["stress"]
    ax.set_title(f"{names[symbol]}    |    Stress net {stressed['net_pips']:+,.1f} pips    |    Max drawdown {stressed['max_drawdown_pips']:,.1f} pips",
                 loc="left",fontsize=10.5,weight="bold",color="#18303d",pad=9)
    ax.axhline(0,linewidth=.85,color="#8799a1")
    ax.axvline(date(2026,6,1),linewidth=1,linestyle=":",color="#a9b7bc")
    ax.set_ylabel("Equity P&L (pips)",fontsize=9.5)
    ax.grid(axis="y",alpha=.2)
    ax.spines[["left","top","right"]].set_visible(False)
    ax.spines["bottom"].set_color("#bccbd3")
    ax.tick_params(axis="both",length=0,labelcolor="#405863",pad=7)
axes[0].legend(loc="best",frameon=False,fontsize=9,ncol=3)
axes[1].xaxis.set_major_locator(MonthLocator())
axes[1].xaxis.set_major_formatter(DateFormatter("%b"))
axes[1].set_xlim(date(2025,12,27),date(2026,11,3))
fig.subplots_adjust(left=.115,right=.97,top=.84,bottom=.122,hspace=.31)
fig.text(.115,.041,"Lines show NY-close equity. Maximum drawdown uses every recorded quote. Dotted vertical line marks the split.",
         fontsize=8.75,color="#405863")
fig.savefig(out/"daily-fx-mean-reversion.png",dpi=160,facecolor="white")


