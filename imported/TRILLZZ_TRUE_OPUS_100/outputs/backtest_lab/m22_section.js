window.renderM22 = function (h) {
  document.getElementById("m22").hidden = false;
  const R = h.result, T = R.train, V = R.valid;
  const v = document.getElementById("o-verdict");
  v.textContent = R.CANDIDATE ? "Candidate" : "Not a candidate: no edge even before fees";
  v.className = "pill " + (R.CANDIDATE ? "gain" : "loss");
  const crit = [["Training 1986–2009 made money after fees", R.criteria.W1_train_net_pos],
                ["Training beat random coin-flip trading (95% bar)", R.criteria["W2_train_twin_p_le_0.05"]],
                ["2010–2024, run once, made money after fees", R.criteria.W3_valid_net_pos],
                ["At least 8 of 15 years profitable in 2010–2024", R.criteria.W4_valid_years_pos_ge_8]]
    .map(([n, ok]) => `<tr><td>${n}</td><td class="${ok ? "pos" : "neg"}">${ok ? "Yes" : "No"}</td></tr>`).join("");
  const per = (n, x) => `<tr><td>${n}</td><td>${x.trades}</td><td class="${x.gross_usd >= 0 ? "pos" : "neg"}">${usd(x.gross_usd)}</td><td class="neg">${usd(-x.cost_usd)}</td><td class="${x.net_usd >= 0 ? "pos" : "neg"}">${usd(x.net_usd)}</td><td>${x.years_pos} / ${x.years}</td><td>${Math.round((1 - x.twin_p) * 100)}%</td></tr>`;
  const trades = h.trades.slice().reverse();
  const trows = trades.map(t => `<tr><td>${t.period === "train" ? "Training" : "Real test"}</td><td>${t.side} USDCAD</td><td>${t.oil_change >= 0 ? "+" : ""}${t.oil_change.toFixed(2)}</td><td>${t.entry_date}</td><td>${t.exit_date}</td><td>${t.why}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("o-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Sealed before running (0b6cedf8). Every Tuesday: if oil rose over the past week, sell USDCAD (buy Canadian dollars) at Wednesday's Federal Reserve rate; if it fell, buy USDCAD. Hold one week, smallest size (0.01 lot), $50 stop, every fee and overnight cost included. Trained on 1986–2009, then run once on 2010–2024.</p>
      <div class="tablewrap"><table><thead><tr><th>Period</th><th>Trades</th><th>Before fees</th><th>Fees</th><th>After fees</th><th>Profitable years</th><th>Beat random</th></tr></thead><tbody>${per("1986–2009 (training)", T)}${per("2010–2024 (real test)", V)}</tbody></table></div>
      <div class="chart" id="o-curve"></div>
      <div class="legend"><span><i style="background:var(--muted)"></i>Before fees</span><span><i style="background:var(--loss)"></i>After fees</span></div>
      <p class="note">Before fees the strategy made almost exactly nothing in both periods: oil going up last week told you nothing about the Canadian dollar next week. After fees it lost steadily. Random coin-flip trading did about as well.</p>
      <div class="tablewrap"><table><thead><tr><th>Win rule (all needed)</th><th>Passed</th></tr></thead><tbody>${crit}</tbody></table></div>
      <h3>Every trade (${trades.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Period</th><th>Trade</th><th>Oil change ($)</th><th>Opened</th><th>Closed</th><th>Why closed</th><th>Result</th></tr></thead><tbody>${trows}</tbody></table></div>
    </div>`;
  let n = 0, gg = 0;
  const gross = [], net = [];
  h.trades.forEach(t => { const ts = Date.parse(t.exit_date); n += t.net_usd; gg += t.gross_usd; net.push([ts, n]); gross.push([ts, gg]); });
  lineChart(document.getElementById("o-curve"), [
    { data: gross, color: "--muted", width: 1.4 },
    { data: net, color: "--loss", width: 1.8 }], { label: "M22 oil to USDCAD running total" });
};
