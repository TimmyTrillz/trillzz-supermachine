window.renderFactory = function (h) {
  document.getElementById("fxf").hidden = false;
  const S = h.summary, cand = S.candidates.length;
  const v = document.getElementById("x-verdict");
  v.textContent = cand ? `${cand} candidate(s) found` : "No candidate: survivors failed on new data";
  v.className = "pill " + (cand ? "gain" : "loss");
  const fams = { A1_MA_CROSS: ["MA crossover", "--hype"], A2_DONCHIAN: ["Channel breakout", "--honest"], A3_TSMOM: ["Trend momentum", "--gain"], B1_ZSCORE_MR: ["Mean reversion", "--loss"] };
  const famRows = Object.entries(S.by_family).map(([k, f]) => `<tr><td>${fams[k][0]}</td><td>${f.n}</td><td>${f.net_pos}</td><td>${f.z_max.toFixed(2)}</td><td>${f.z_ge_threshold}</td></tr>`).join("");
  const vrows = h.valid.map(x => {
    const tr = h.train_points.find(p => p.id === x.id);
    const pr = Object.entries(x.params).filter(([k]) => k !== "rebalance").map(([k, val]) => `${k}=${val}`).join(", ");
    return `<tr><td>${x.id}</td><td>${pr}</td><td class="pos">${usd(tr.net)}</td><td class="${x.net >= 0 ? "pos" : "neg"}">${usd(x.net)}</td><td>${Object.values(x.by_year).filter(y => y > 0).length} / 15</td><td>${x.CANDIDATE ? "Yes" : "No"}</td></tr>`;
  }).join("");
  const trades = h.valid.flatMap(x => x.trades_list.map(t => ({ ...t, id: x.id }))).sort((a, b) => b.exit_date.localeCompare(a.exit_date));
  const trows = trades.map(t => `<tr><td>${t.id}</td><td>${t.pair}</td><td>${t.side}</td><td>${t.entry_date}</td><td>${t.exit_date}</td><td>${t.why}</td><td class="${t.net_usd >= 0 ? "pos" : "neg"}">${usd(t.net_usd)}</td></tr>`).join("");
  document.getElementById("x-body").innerHTML = `
    <div style="display:grid;gap:16px">
      <p>Sealed before running (8f6427d3; settings file c288fe2c). 177 settings across 4 strategy types, each trading all 7 dollar pairs at the smallest size with today's fees and overnight costs, on 40 years of Federal Reserve daily rates. Trained on 1985–2009; the best 5 that beat random trading by the strict bar (z of ${S.z_threshold_training.toFixed(2)} or more) were then run once on 2010–2024, data they had never seen.</p>
      <h3>Training 1985–2009: all 177 settings</h3>
      <div class="chart" id="x-scatter"></div>
      <div class="legend">${Object.values(fams).map(([n, c]) => `<span><i style="background:var(${c})"></i>${n}</span>`).join("")}<span><i style="background:var(--ink)"></i>dashed line = survival bar</span></div>
      <div class="tablewrap"><table><thead><tr><th>Type</th><th>Settings</th><th>Profitable in training</th><th>Best z</th><th>Passed the strict bar</th></tr></thead><tbody>${famRows}</tbody></table></div>
      <h3>The 5 survivors: training vs the real test</h3>
      <div class="tablewrap"><table><thead><tr><th>ID</th><th>Settings</th><th>1985–2009</th><th>2010–2024</th><th>Profitable years</th><th>Candidate</th></tr></thead><tbody>${vrows}</tbody></table></div>
      <div class="chart" id="x-valid"></div>
      <div class="legend"><span><i style="background:var(--loss)"></i>Each survivor's running total on 2010–2024, after all costs</span></div>
      <p class="note">The survivors made strong profits for 25 years, then lost money in 11 to 13 of the next 15 years. Picking the best past settings found settings that worked in the old market, not ones that work now.</p>
      <h3>Every survivor trade in the real test (${trades.length})</h3>
      <div class="tablewrap" style="max-height:340px;overflow-y:auto"><table><thead><tr><th>ID</th><th>Pair</th><th>Side</th><th>Opened</th><th>Closed</th><th>Why</th><th>Result</th></tr></thead><tbody>${trows}</tbody></table></div>
    </div>`;
  // scatter: z vs net
  const P = h.train_points, W = 860, H = 300, L = 62, R = 16, T = 14, B = 34;
  const xs = P.map(p => p.z), ys = P.map(p => p.net);
  const x0 = Math.min(...xs, -1) - 0.2, x1 = Math.max(...xs, S.z_threshold_training) + 0.3, y0 = Math.min(...ys, 0) * 1.08, y1 = Math.max(...ys, 0) * 1.08;
  const X = z => L + (z - x0) / (x1 - x0) * (W - L - R), Y = n => T + (y1 - n) / (y1 - y0) * (H - T - B);
  let s = "";
  const ys_ = niceStep((y1 - y0) / 5);
  for (let v = Math.ceil(y0 / ys_) * ys_; v <= y1; v += ys_) s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${css(v === 0 ? '--muted' : '--grid')}"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${css('--muted')}" font-family="${css('--mono')}">${usd(v)}</text>`;
  for (let z = Math.ceil(x0); z <= x1; z++) s += `<text x="${X(z)}" y="${H - B + 18}" text-anchor="middle" font-size="11" fill="${css('--muted')}" font-family="${css('--mono')}">z ${z}</text>`;
  s += `<line x1="${X(S.z_threshold_training)}" x2="${X(S.z_threshold_training)}" y1="${T}" y2="${H - B}" stroke="${css('--ink')}" stroke-dasharray="4 3"/>`;
  P.forEach(p => s += `<circle cx="${X(p.z)}" cy="${Y(p.net)}" r="4" fill="${css(fams[p.family][1])}" fill-opacity="0.75"/>`);
  document.getElementById("x-scatter").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="training results scatter">${s}</svg>`;
  // validation curves
  const series = h.valid.map(x => { let e = 0; const d = x.trades_list.slice().sort((a, b) => a.exit_date.localeCompare(b.exit_date)).map(t => [Date.parse(t.exit_date), (e += t.net_usd)]); return { data: d.length ? d : [[Date.parse("2010-01-01"), 0]], color: "--loss", width: 1.6 }; });
  lineChart(document.getElementById("x-valid"), series, { label: "survivors validation equity" });
};