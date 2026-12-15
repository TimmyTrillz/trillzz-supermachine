import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"work"/"vendor"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out=root/"outputs"
d=json.loads((out/"fx-yen-shock-results.json").read_text())
fig,axes=plt.subplots(1,2,figsize=(10.6,5.25),sharex=True)
fig.patch.set_facecolor("white")
fig.text(.091,.937,"The yen-shock veto improved carry P&L but failed its gates",
         fontsize=18,weight="bold",color="#17323e")
fig.text(.091,.884,"Stressed execution, verified OANDA swaps and 39 matched random calendars per period",
         fontsize=10.2,color="#405963")
for ax,(label,record),title in zip(axes,d["cohorts"].items(),["January–May 2026","June–October 2026"]):
    pool=[x for x in record["controls"]["draws"] if x["status"]=="accepted"]
    ax.scatter([x["max_drawdown_usd"] for x in pool],[x["net_usd"] for x in pool],
               color="#738793",alpha=.48,s=36,label="Matched random calendars")
    for name,color,marker,title2 in [("baseline","#176b77","s","Original carry"),
                                     ("candidate","#a6462d","D","Yen-shock veto")]:
        row=record[name]["models"]["stress"]
        ax.scatter(row["max_drawdown_usd"],row["net_usd"],color=color,marker=marker,s=69,
                   zorder=5,label=title2,edgecolor="white",linewidth=.6)
    ax.axvline(30,color="#8a625b",lw=1.1,ls=":",label="$30 drawdown limit")
    ax.axhline(0,color="#85979f",lw=.8)
    ax.set_title(title,loc="left",fontsize=11.5,weight="bold",color="#17323e",pad=9)
    ax.set_xlabel("Max tick-marked drawdown (USD)",fontsize=9.5)
    ax.set_ylabel("Stressed net P&L (USD)",fontsize=9.5)
    ax.grid(axis="y",alpha=.22)
    ax.spines[["right","top","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#b9c9d0")
    ax.tick_params(axis="both",length=0,labelcolor="#405963",pad=6)
axes[0].set_xlim(20,50)
handles,labels=axes[0].get_legend_handles_labels()
fig.legend(handles,labels,loc="lower left",bbox_to_anchor=(.084,.012),frameon=False,ncol=4,fontsize=8.5)
fig.subplots_adjust(left=.091,right=.972,top=.796,bottom=.175,wspace=.32)
fig.savefig(out/"fx-yen-shock-controls.png",dpi=160,facecolor="white")

