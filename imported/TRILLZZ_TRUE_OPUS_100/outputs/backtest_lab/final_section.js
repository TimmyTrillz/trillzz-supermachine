window.renderRun = function (h, sec, p, intro) {
  document.getElementById(sec).hidden = false;
  const v = document.getElementById(p + "-verdict");
  v.textContent = h.WIN ? "Met all 4 win rules" : (h.net_usd > 0 ? "Profitable, but did not meet the win rules" : "Lost money: did not win");
  v.className = "pill " + (h.WIN ? "gain" : h.net_usd > 0 ? "hype" : "loss");
  const checks = [
    [h.shutdown ? `Hit the 7% safety stop on ${h.shutdown.slice(0,10)}` : "Never hit the 7% safety stop (FundedNext's 8% limit never approached)", h.W.W1_no_shutdown],
    ["Made money after all costs", h.W.W2_net_positive],
    [`Profitable in at least 9 of 14 years (got ${h.years_positive})`, h.W.W3_9_of_14_years],
    [`Averaged at least 4% a year (got ${h.net_pct_per_year}%)`, h.W.W4_avg_4pct_per_year],
  ].map(([t, ok]) => `<li><b class="${ok ? "pos" : "neg"}">${ok ? "Pass" : "Fail"}</b> · ${t}</li>`).join("");
  const c = h.challenge_phase1_by_start_month;
  const sym = Object.entries(h.by_symbol).map(([s, x]) => `<tr><td>${s}</td><td class="${x >= 0 ? "pos" : "neg"}">${usd(x)}</td></tr>`).join("");
  const rows = h.trades_list.slice().reverse().map(t => `<tr><td>${t.symbol}</td><td>${t.dir}</td><td>${t.entry_time.slice(0, 10)}</td><td>${t.exit_time.slice(0, 10)}</td><td>${t.reason}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById(p + "-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>${intro}</p>
      <div class="chart" id="${p}-chart"></div>
      <div class="legend"><span><i style="background:var(--honest)"></i>Account result after every closed trade, all modelled costs included</span></div>
      <div class="stats">
        ${stat("Final result after costs (14 years)", usd(h.net_usd), h.net_usd >= 0 ? "pos" : "neg")}
        ${stat("Per year, on $25,000", h.net_pct_per_year + "%", "")}
        ${stat("Trend profit before costs", usd(h.gross_usd), h.gross_usd >= 0 ? "pos" : "neg")}
        ${stat("Overnight fees paid", usd(-h.carry_usd), "neg")}
        ${stat(`Trades (${h.wins} winners)`, h.trades, "")}
        ${stat("Worst drop from a high", usd(h.max_drawdown_usd), "neg")}
      </div>
      <h3>Profit or loss by year</h3>
      <div class="chart" id="${p}-years"></div>
      <h3>Did it meet the win rules set before the test?</h3>
      <ul class="rules">${checks}</ul>
      <h3>Would it have passed a Phase-1 challenge (+8% before −8%)?</h3>
      <p>Starting it in each of the ${c.start_months} months from 2011 to 2023: it reached +8% first in <b>${c.pass}</b>, hit −8% first in <b>${c.fail}</b>, and neither by the end of 2024 in <b>${c.neither}</b>. When it passed, the median wait was <b>${c.median_months_to_pass} months</b>. This is a rough estimate from closed trades, it ignores Phase 2 and the EA fee, and a bot with no edge at all would also pass a fair share of the time.</p>
      <h3>By market</h3>
      <div class="tablewrap"><table><thead><tr><th>Market</th><th>Result</th></tr></thead><tbody>${sym}</tbody></table></div>
      <h3>Every trade (${h.trades_list.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>Market</th><th>Side</th><th>Opened</th><th>Closed</th><th>Why closed</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table></div>
      <p class="note">Statistical check: needed 0.15 or less, got ${h.S_req.toFixed(3)}. Today's swap rates were applied to all years. The account settings were chosen after seeing the test above, which is disclosed in the sealed rules.</p>
    </div>`;
  lineChart(document.getElementById(p + "-chart"), [{ data: h.curve.map(([t, x]) => [Date.parse(t), x]), color: "--honest", width: 2.5 }], { label: "equity" });
  const yrs = Object.keys(h.by_year);
  barChart(document.getElementById(p + "-years"), Object.values(h.by_year), "profit by year");
  [...document.querySelectorAll("#" + p + "-years svg text")].filter(t => t.textContent.startsWith("#")).forEach((t, i) => t.textContent = "'" + yrs[i].slice(2));
};
window.renderFinal = function (h) { renderRun(h, "final", "f", "Sealed before the run (fingerprint f19e62e0) and run once. Same signal as the test above, on a $25,000 account: 0.75% risk per trade, up to 4 trades, and a 3% daily and 7% total safety stop inside FundedNext's 4% and 8% limits. Overnight fees from the real demo rates."); };
window.renderMT3 = function (h) { renderRun(h, "mt3", "m", `Sealed before the run (fingerprint d451b467) and run once. Same $25k account and costs as S-MT2, with three cost-cutting rules decided in advance: hold each trade until its year-long trend flips, enter only strong trends, and skip trades whose overnight fees would eat more than half of a typical trend move. Median hold: ${h.median_hold_days} days.`); };
