import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "work" / "vendor"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

results = json.loads((root / "outputs" / "backtest-results.json").read_text())
combined = results["strategies"]["EUR combined"]["all"]["exits"]
fig, axes = plt.subplots(2, 1, figsize=(10, 7.0), sharex=True)
fig.patch.set_facecolor("#ffffff")
fig.text(0.115, 0.95, "EUR/USD session drift lost under both cost scenarios",
         fontsize=19, color="#142a37", weight="bold")
fig.text(0.115, 0.911, "European short and U.S. long  |  HistData bid/ask ticks  |  May–October 2026",
         color="#435761", fontsize=10.5)
variants = [
    ("time", "Time exit only", "#176b78", "-"),
    ("static_atr", "Fixed 2 ATR stop", "#40568b", "--"),
    ("trailing_atr", "Trailing 2 ATR stop", "#b04b30", "-."),
]
span = date(2026, 8, 1)
for ax, (cost, title) in zip(axes, [
    ("base", "Base  ·  quoted spread + 1.1 pips per trade"),
    ("stress", "Stress  ·  quoted spread + 2.7 pips per trade"),
]):
    for variant, label, color, style in variants:
        daily = combined[variant][cost]["daily_net"]
        days = [date(2026, 4, 30)] + [date.fromisoformat(s) for s in daily]
        curve = np.r_[0, np.cumsum(list(daily.values()))]
        ax.plot(days, curve, lw=2.0, ls=style, color=color, label=label)
    ax.set_title(title, loc="left", weight="bold", fontsize=11, pad=10, color="#142a37")
    ax.set_ylabel("Net pips", fontsize=10)
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#81949d", lw=0.9)
    ax.axvline(span, color="#becbd1", lw=1.2, ls=":")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c8d3d9")
    ax.tick_params(axis="both", length=0, labelcolor="#435761", pad=7)
axes[0].legend(loc="lower left", frameon=False, fontsize=9)
axes[1].xaxis.set_major_locator(mdates.MonthLocator())
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
axes[1].set_xlim(date(2026, 4, 29), date(2026, 11, 2))
fig.subplots_adjust(left=0.115, right=0.96, top=0.845, bottom=0.125, hspace=0.32)
fig.text(0.115, 0.038, "Closing P&L shown. The results file also reports drawdown marked on every quote. Dotted line marks the evaluation split.",
         fontsize=8.8, color="#435761")
fig.savefig(root / "outputs" / "eurusd-session-drift.png", dpi=160, facecolor="white")

