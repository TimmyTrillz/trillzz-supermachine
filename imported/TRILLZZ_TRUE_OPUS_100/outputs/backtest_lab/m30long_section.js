window.renderM30L = function (h) {
  document.getElementById("m30l").hidden = false;
  const v = document.getElementById("l-verdict");
  v.textContent = h.WIN ? "Met all 4 win rules" : "Lost money: did not win";
  v.className = "pill " + (h.WIN ? "gain" : "loss");
  const keys = Object.keys(h.W);
  const labels = {
    W1_net_positive: "Made money after all costs",
    W2_beats_95pct_twins: `Beat at least 95% of 1,000 random-direction copies (beat ${Math.round(h.twin_beat_share * 100)}%)`,
    W4_2010_2024_positive: `Still made money from 2010 to 2024 (${usd(h.post2010_usd)})`,
  };
  const checks = keys.map(k => {
    const t = labels[k] || `Profitable in at least ${h.years_needed} of ${h.full_years} full years (got ${h.years_positive})`;
    return `<li><b class="${h.W[k] ? "pos" : "neg"}">${h.W[k] ? "Pass" : "Fail"}</b> · ${t}</li>`;
  }).join("");
  const pair = Object.entries(h.by_pair).map(([s, x]) => `<tr><td>${s}</td><td class="${x >= 0 ? "pos" : "neg"}">${usd(x)}</td></tr>`).join("");
  const rows = h.trades_list.slice().reverse().map(t => `<tr><td>${t.week}</td><td>${t.pair}</td><td>${t.side}</td><td>${t.z.toFixed(2)}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("l-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Sealed before the run (3709a3ce, plus amendment 4e7554f3: euro only from 1999). Each week it finds the currencies where big speculators are most one-sided (CFTC data) and bets against them for one week, on up to 3 of 7 dollar pairs, at the smallest trade size. Prices are Federal Reserve daily rates, costs are today's retail costs, and it ran once over 1992–2024.</p>
      <div class="chart" id="l-chart"></div>
      <div class="legend"><span><i style="background:var(--honest)"></i>Running total after every trade, all costs included</span></div>
      <div class="stats">
        ${stat("Final result after costs (32 years)", usd(h.net_usd), h.net_usd >= 0 ? "pos" : "neg")}
        ${stat("Before costs", usd(h.gross_usd), h.gross_usd >= 0 ? "pos" : "neg")}
        ${stat("Costs paid", usd(-h.costs_usd), "neg")}
        ${stat(`Trades (${h.wins} winners)`, h.trades, "")}
        ${stat("Worst drop from a high", usd(h.max_drawdown_usd), "neg")}
        ${stat("2010–2024 only", usd(h.post2010_usd), h.post2010_usd >= 0 ? "pos" : "neg")}
      </div>
      <h3>Against 1,000 random-direction copies</h3>
      <div class="chart" id="l-twins"></div>
      <p class="note">Each bar is a group of random copies that took the same trades in the same weeks but picked buy or sell at random. The dashed line is the real strategy. It beat ${Math.round(h.twin_beat_share * 100)}% of them; a real edge needed 95%.</p>
      <h3>Profit or loss by year</h3>
      <div class="chart" id="l-years"></div>
      <h3>Did it meet the win rules set before the test?</h3>
      <ul class="rules">${checks}</ul>
      <h3>By pair</h3>
      <div class="tablewrap"><table><thead><tr><th>Pair</th><th>Result</th></tr></thead><tbody>${pair}</tbody></table></div>
      <h3>Every trade (${h.trades_list.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Week</th><th>Pair</th><th>Side</th><th>Crowding z</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table></div>
    </div>`;
  lineChart(document.getElementById("l-chart"), [{ data: h.curve.map(([t, x]) => [Date.parse(t), x]), color: "--honest", width: 2 }], { label: "M30-LONG equity" });
  const yrs = Object.keys(h.by_year);
  barChart(document.getElementById("l-years"), Object.values(h.by_year), "profit by year");
  [...document.querySelectorAll("#l-years svg text")].filter(t => t.textContent.startsWith("#")).forEach((t, i) => t.textContent = "'" + yrs[i].slice(2));
  // twin histogram
  const tw = h.twins, lo = Math.min(...tw, h.net_usd), hi = Math.max(...tw, h.net_usd), nb = 30, bw = (hi - lo) / nb || 1;
  const counts = new Array(nb).fill(0); tw.forEach(x => counts[Math.min(nb - 1, Math.floor((x - lo) / bw))]++);
  const W = 860, H = 200, L = 40, R = 16, T = 10, B = 28, mx = Math.max(...counts);
  let s = "";
  counts.forEach((c, i) => { const x = L + i * (W - L - R) / nb, w = (W - L - R) / nb * 0.85, hh = c / mx * (H - T - B);
    s += `<rect x="${x}" y="${H - B - hh}" width="${w}" height="${hh}" fill="${css('--muted')}" opacity="0.55"/>`; });
  const X = v => L + (v - lo) / (hi - lo) * (W - L - R);
  s += `<line x1="${X(h.net_usd)}" x2="${X(h.net_usd)}" y1="${T}" y2="${H - B}" stroke="${css('--loss')}" stroke-width="2.5" stroke-dasharray="5 3"/>`;
  s += `<text x="${X(h.net_usd) + 6}" y="${T + 12}" font-size="11" fill="${css('--loss')}" font-family="${css('--mono')}">strategy ${usd(h.net_usd)}</text>`;
  [lo, (lo + hi) / 2, hi].forEach(v => s += `<text x="${X(v)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="${css('--muted')}" font-family="${css('--mono')}">${usd(v)}</text>`);
  document.getElementById("l-twins").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="random twin distribution">${s}</svg>`;
};