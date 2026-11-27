window.renderM63R = function (h) {
  document.getElementById("m63r").hidden = false;
  const R = h.result, S = R.summary, G = R.gate, X = R.sensitivity;
  const v = document.getElementById("f-verdict");
  v.textContent = R.WIN ? "Win" : "Not a win: lost even at the cheapest cost";
  v.className = "pill " + (R.WIN ? "gain" : "loss");
  const crit = [["Never hit the 7% overall stop", R.criteria.W1_7pct_stop_never_hit],
                ["Made money 2015-2024 after costs", R.criteria.W2_net_pos],
                ["Beat 95% of random coin-flip twins", R.criteria.W3_beats_95pct_twins],
                ["Made money 2020-2024", R.criteria.W4_2020_2024_pos],
                ["7 of 10 years profitable", R.criteria.W5_7of10_years_pos],
                ["At least 4% a year ($1,000 on $25k)", R.criteria.W6_4pct_per_year]]
    .map(([n, ok]) => `<tr><td>${n}</td><td class="${ok ? "pos" : "neg"}">${ok ? "Yes" : "No"}</td></tr>`).join("");
  const srow = (c, x) => `<tr><td>$${c}/oz${c === "0.35" ? " (decides)" : ""}</td><td class="${x.net_usd >= 0 ? "pos" : "neg"}">${usd(x.net_usd)}</td><td class="${x.net_2020_2024 >= 0 ? "pos" : "neg"}">${usd(x.net_2020_2024)}</td><td>${x.years_positive} / 10</td><td>${x.halted || "never"}</td></tr>`;
  const sens = srow("0.15", X["0.15"]) + srow("0.35", { net_usd: S.net_usd, net_2020_2024: S.net_2020_2024, years_positive: S.years_positive, halted: R.halted_on }) + srow("0.69", X["0.69"]) + srow("0.94", X["0.94"]);
  const trades = h.trades.slice().reverse();
  const trows = trades.map(t => `<tr><td>${t.date}</td><td>${t.side}</td><td>${t.runup_pct}%</td><td>${t.entry}</td><td>${t.exit}</td><td>${t.why}</td><td>${t.lots}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("f-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Originally sealed 39422525. Reopened by amendment RA1 (fd6ad641), which changes ONLY the cost, to $0.35/oz, based on your FundedNext Stellar Lite numbers. Rule: each day, measure gold's move from 08:00 London to just after the 15:00 PM fix, then bet on part of it reversing. Enter 15:15 London, exit 20:45 London, stop 3x the recent window size, target 4x the stop, $187.50 risk on $25k. The gate passed at the new cost (strictness ${G.S_req} vs 0.150), so the replay ran once.</p>
      <div class="tablewrap"><table><thead><tr><th>Cost per ounce</th><th>2015-2024</th><th>2020-2024</th><th>Profitable years</th><th>7% overall stop hit</th></tr></thead><tbody>${sens}</tbody></table></div>
      <div class="chart" id="f-curve"></div>
      <div class="legend"><span><i style="background:var(--loss)"></i>Running total at $0.35/oz (decision cost)</span></div>
      <p class="note">${S.trades} trades, about ${S.trades_per_month} a month, ${Math.round(S.win_rate * 100)}% winners. It made money only in 2015 and lost every year after, even at the cheapest $0.15 cost. Random coin-flip directions did nearly as well (it beat ${Math.round(R.twin_beat_share * 100)}% of them; 95% needed). The gold fix reversal is not an edge in 2015-2024.</p>
      <div class="tablewrap"><table><thead><tr><th>Win rule (all needed)</th><th>Passed</th></tr></thead><tbody>${crit}</tbody></table></div>
      <h3>Every trade (${trades.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Date</th><th>Side</th><th>Run-up</th><th>Entry</th><th>Exit</th><th>Why</th><th>Lots</th><th>Result</th></tr></thead><tbody>${trows}</tbody></table></div>
    </div>`;
  let n = 0;
  const net = h.trades.map(t => [Date.parse(t.date), (n += t.net_usd)]);
  lineChart(document.getElementById("f-curve"), [{ data: net, color: "--loss", width: 1.6 }], { label: "M63-RA1 running total" });
};
