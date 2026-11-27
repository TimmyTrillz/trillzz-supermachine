window.renderHonest = function (h) {
  const v = document.getElementById("h-verdict");
  v.textContent = h.WIN ? "Met all 4 win rules" : "Did not win";
  v.className = "pill " + (h.WIN ? "gain" : "loss");
  const checks = [
    ["Account never shut down by the $300 limit", h.W.W1_no_shutdown],
    ["Made money after all costs", h.W.W2_net_positive],
    ["Profitable in at least 9 of 14 years", h.W.W3_9_of_14_years],
    ["Worst drop stayed under $300", h.W.W4_drawdown_under_300],
  ].map(([t, ok]) => `<li><b class="${ok ? "pos" : "neg"}">${ok ? "Pass" : "Fail"}</b> · ${t}</li>`).join("");
  const sym = Object.entries(h.by_symbol).map(([s, x]) => `<tr><td>${s}</td><td class="${x >= 0 ? "pos" : "neg"}">${usd(x)}</td></tr>`).join("");
  const rows = h.trades_list.slice().reverse().map(t => `<tr><td>${t.symbol}</td><td>${t.dir}</td><td>${t.entry_time.slice(0, 10)}</td><td>${t.exit_time.slice(0, 10)}</td><td>${t.reason}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("h-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Rules locked and sealed before the test (fingerprint 569d322b), run once on 12 markets: 7 currency pairs, gold, silver, S&amp;P 500, Dow and DAX. Every week it holds the 3 strongest year-long trends it can afford, risks at most $50 per trade, and stops at 3 weeks' worth of normal movement.</p>
      <div class="chart" id="h-chart"></div>
      <div class="legend"><span><i style="background:var(--honest)"></i>Account result after every closed trade, all costs included</span></div>
      <div class="stats">
        ${stat("Final result after all costs", usd(h.net_usd), h.net_usd >= 0 ? "pos" : "neg")}
        ${stat("Trend profit before costs", usd(h.gross_usd), h.gross_usd >= 0 ? "pos" : "neg")}
        ${stat("Overnight financing paid", usd(-h.carry_usd), "neg")}
        ${stat(`Trades (${h.wins} winners)`, h.trades, "")}
        ${stat("Worst drop from a high", usd(h.max_drawdown_usd), "neg")}
        ${stat("Profitable years", h.years_positive + " of 14", "")}
      </div>
      <h3>Profit or loss by year</h3>
      <div class="chart" id="h-years"></div>
      <p class="note">From mid-2019 the account sat about $285 down. Any new $50 trade could have pushed it past the $300 limit, so the safety rule blocked every new entry. That is why 2020–2024 show $0.</p>
      <h3>Did it meet the win rules set before the test?</h3>
      <ul class="rules">${checks}</ul>
      <h3>By market</h3>
      <div class="tablewrap"><table><thead><tr><th>Market</th><th>Result</th></tr></thead><tbody>${sym}</tbody></table></div>
      <h3>Every trade (${h.trades_list.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Market</th><th>Side</th><th>Opened</th><th>Closed</th><th>Why closed</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table></div>
      <p class="note">Statistical check before the test: needed 0.15 or less, got ${h.gate.S_req.toFixed(3)} (fail). Overnight financing on metals and indices was assumed at 6% a year in both directions, a deliberately cautious guess; the real demo rates were not available.</p>
    </div>`;
  lineChart(document.getElementById("h-chart"), [{ data: h.curve.map(([t, x]) => [Date.parse(t), x]), color: "--honest", width: 2.5 }], { label: "multi-asset trend equity" });
  const yrs = Object.keys(h.by_year), vals = Object.values(h.by_year);
  barChart(document.getElementById("h-years"), vals, "profit by year");
  document.querySelectorAll("#h-years svg text").forEach((el, i) => { const k = [...document.querySelectorAll("#h-years svg text")].filter(t => t.textContent.startsWith("#")); });
  [...document.querySelectorAll("#h-years svg text")].filter(t => t.textContent.startsWith("#")).forEach((t, i) => t.textContent = "'" + yrs[i].slice(2));
};