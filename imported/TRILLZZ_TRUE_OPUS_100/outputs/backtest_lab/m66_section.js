window.renderM66 = function (h) {
  document.getElementById("m66").hidden = false;
  const R = h.result, F = R.full, A = R.first_half, B = R.second_half, C = R["info_spread_0.35"];
  const v = document.getElementById("g-verdict");
  v.textContent = R.WIN ? "Win" : "Not a win at real costs";
  v.className = "pill " + (R.WIN ? "gain" : "loss");
  const row = (n, x) => `<tr><td>${n}</td><td>${x.trades}</td><td>${(x.trades_per_month || 0).toFixed(1)}</td><td class="${x.gross_usd >= 0 ? "pos" : "neg"}">${usd(x.gross_usd)}</td><td class="neg">${usd(-x.cost_usd)}</td><td class="${x.net_usd >= 0 ? "pos" : "neg"}">${usd(x.net_usd)}</td><td>${Math.round(x.win_rate * 100)}%</td><td>${usd(-x.max_drawdown_usd)}</td><td>${x.years_positive} / ${x.years}</td></tr>`;
  const crit = [["Made money 2010-2024 after costs", R.criteria.W1_full_net_pos],
                ["Beat random coin-flip trading (95% bar)", R.criteria["W2_twin_p_le_0.05"]],
                ["Made money 2018-2024", R.criteria.W3_2018_2024_net_pos],
                ["At least 9 of 15 years profitable", R.criteria.W4_years_pos_ge_9]]
    .map(([n, ok]) => `<tr><td>${n}</td><td class="${ok ? "pos" : "neg"}">${ok ? "Yes" : "No"}</td></tr>`).join("");
  const trades = h.trades.slice().reverse();
  const trows = trades.map(t => `<tr><td>${t.entry_time}</td><td>${t.side}</td><td>${t.entry}</td><td>${t.exit_time}</td><td>${t.exit}</td><td>${t.why}</td><td>${t.lots}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("g-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Sealed before running (061e82bd). From the one "worth testing" video in OPUS 1's triage (DaviddTech: trend/breakout with ATR stops and fixed targets). Rules: if gold closes above its 10-day high, buy at the next day's open (below the 10-day low: sell). Stop and target both 2 x ATR, so win and loss are the same size. No Friday entries, everything closed by Friday 21:45, at most 3 trades a week, one at a time, $125 risk (0.5% of $25k) per trade. Costs use the project's sealed gold figures: spread $2.92, slippage, $7 commission per lot per side, overnight fees.</p>
      <div class="tablewrap"><table><thead><tr><th>Period</th><th>Trades</th><th>Per month</th><th>Before costs</th><th>Costs</th><th>After costs</th><th>Win rate</th><th>Worst drop</th><th>Profitable years</th></tr></thead><tbody>${row("2010-2024", F)}${row("2010-2017", A)}${row("2018-2024", B)}${row("2010-2024 if spread were $0.35 (information only)", C)}</tbody></table></div>
      <div class="chart" id="g-curve"></div>
      <div class="legend"><span><i style="background:var(--loss)"></i>After real (sealed) costs</span><span><i style="background:var(--muted)"></i>If the spread were $0.35 (information only)</span></div>
      <p class="note">The breakout picks the right direction more often than chance: random directions lost about ${usd(-R.twin_median)} with the same trades. But it only traded about ${F.trades_per_month.toFixed(1)} times a month, not 2-3 times a week. At the sealed $2.92 spread, costs ate more than the edge. Even at a $0.35 spread it made almost nothing after 2017.</p>
      <div class="tablewrap"><table><thead><tr><th>Win rule (all needed)</th><th>Passed</th></tr></thead><tbody>${crit}</tbody></table></div>
      <h3>Every trade (${trades.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Opened</th><th>Side</th><th>Entry</th><th>Closed</th><th>Exit</th><th>Why</th><th>Lots</th><th>Result</th></tr></thead><tbody>${trows}</tbody></table></div>
    </div>`;
  let n = 0, m = 0;
  const net = h.trades.map(t => [Date.parse(t.exit_time.slice(0, 10)), (n += t.net_usd)]);
  const cheap = h.cheap_curve.map(([d, x]) => [Date.parse(d), (m += x)]);
  lineChart(document.getElementById("g-curve"), [
    { data: cheap, color: "--muted", width: 1.4 },
    { data: net, color: "--loss", width: 1.8 }], { label: "M66 gold breakout running total" });
};
