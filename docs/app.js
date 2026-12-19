let DATASET = null;
let SCATTER_CHART = null;
let NERD_WEIGHT = 0.5;
let SCATTER_TYPE = "all";
let DISAGREE_TYPE = "all";
let SHOWDOWN_TYPE = "hitter";

const ARCHETYPE_COLORS = {
  "Unanimous Superstar": "#a855f7",
  "Old Head Folk Hero": "#f59e0b",
  "Empty Batting Average": "#fb923c",
  "Statcast Darling": "#06b6d4",
  "Three True Outcomes Demon": "#3b82f6",
  "Wins-Are-A-Team-Stat Victim": "#f43f5e",
  "Balanced Ballplayer": "#64748b",
};

function blendedScore(p, w = NERD_WEIGHT) {
  return Number((((1 - w) * p.old_head_score) + (w * p.nerd_score)).toFixed(1));
}

function fmtAvg(v) {
  if (v === undefined || v === null) return "—";
  return Number(v).toFixed(3).replace(/^0/, "");
}

function fmtDiff(d) {
  return (d >= 0 ? "+" : "") + Number(d).toFixed(1);
}

function archClass(arch) {
  if (arch === "Unanimous Superstar") return "arch-superstar";
  if (arch === "Old Head Folk Hero" || arch === "Empty Batting Average") return "arch-old";
  if (arch === "Statcast Darling") return "arch-nerd";
  if (arch === "Three True Outcomes Demon") return "arch-tto";
  if (arch === "Wins-Are-A-Team-Stat Victim") return "arch-victim";
  return "";
}

function keyStatLine(p) {
  if (p.player_type === "hitter") {
    const xw = p.xwoba ? ` • ${fmtAvg(p.xwoba)} xwOBA` : "";
    const brl = p.barrel_pct != null ? ` • ${Number(p.barrel_pct).toFixed(1)}% Brl` : "";
    return `${fmtAvg(p.avg)} AVG • ${p.hr} HR • ${p.rbi} RBI • ${fmtAvg(p.obp)} OBP${xw}${brl}`;
  }
  const sv = p.saves > 0 ? ` • ${p.saves} SV` : "";
  const xera = p.xera != null ? ` • ${Number(p.xera).toFixed(2)} xERA` : "";
  return `${p.wins}-${p.losses}${sv} • ${Number(p.era).toFixed(2)} ERA • ${Number(p.fip).toFixed(2)} FIP${xera} • ${p.k_minus_bb_pct}% K-BB`;
}

function philosophyLabel(pct) {
  if (pct <= 10) return "1978 BBWAA Voter (Pure Old Head)";
  if (pct <= 35) return "Sports Talk Radio Traditionalist";
  if (pct <= 64) return "Balanced Front Office";
  if (pct <= 89) return "Modern Analytics Department";
  return "Statcast Lab Rat (Pure Computer Nerd)";
}

function renderLiveTop5() {
  const ranked = [...DATASET.players]
    .map(p => ({ ...p, live: blendedScore(p) }))
    .sort((a, b) => b.live - a.live)
    .slice(0, 5);

  const el = document.getElementById("live-top5");
  el.innerHTML = ranked.map((p, idx) => `
    <div class="top5-card">
      <div class="top5-rank"><span>#${idx + 1} • ${p.team_abbr || p.team} ${p.position}</span><span class="mono">${fmtDiff(p.disagreement)}</span></div>
      <div class="top5-name">${p.name}</div>
      <div class="top5-score">${p.live.toFixed(1)}</div>
      <div class="top5-mini">OH ${p.old_head_score} · Nerd ${p.nerd_score}</div>
    </div>
  `).join("");
}

function renderScatter() {
  const players = DATASET.players.filter(p => SCATTER_TYPE === "all" || p.player_type === SCATTER_TYPE);
  const grouped = {};
  for (const p of players) {
    if (!grouped[p.archetype]) grouped[p.archetype] = [];
    grouped[p.archetype].push({ x: p.old_head_score, y: p.nerd_score, player: p });
  }

  const datasets = Object.entries(grouped).map(([arch, pts]) => ({
    label: arch,
    data: pts,
    backgroundColor: ARCHETYPE_COLORS[arch] || "#94a3b8",
    pointRadius: 5.5,
    pointHoverRadius: 8,
  }));

  // Diagonal reference line y = x
  datasets.push({
    label: "Consensus Line (OH = Nerd)",
    data: [{ x: 0, y: 0 }, { x: 100, y: 100 }],
    type: "line",
    borderColor: "rgba(255,255,255,0.22)",
    borderDash: [6, 6],
    borderWidth: 1.5,
    pointRadius: 0,
    fill: false,
  });

  const ctx = document.getElementById("scatterChart").getContext("2d");
  if (SCATTER_CHART) SCATTER_CHART.destroy();

  SCATTER_CHART = new Chart(ctx, {
    type: "scatter",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      onClick: (_, elements) => {
        if (!elements.length) return;
        const { datasetIndex, index } = elements[0];
        const pt = SCATTER_CHART.data.datasets[datasetIndex].data[index];
        if (pt && pt.player) {
          loadIntoShowdown(pt.player);
        }
      },
      plugins: {
        legend: { labels: { color: "#d1d5db", usePointStyle: true, boxWidth: 8 } },
        tooltip: {
          backgroundColor: "#0f172a",
          borderColor: "#334155",
          borderWidth: 1,
          callbacks: {
            label: (ctx) => {
              const p = ctx.raw.player;
              if (!p) return "";
              return [
                `${p.name} (${p.team_abbr || p.team} ${p.position}) — ${p.archetype}`,
                `Old Head: ${p.old_head_score} | Nerd: ${p.nerd_score} | Diff: ${fmtDiff(p.disagreement)}`,
                keyStatLine(p),
              ];
            },
          },
        },
      },
      scales: {
        x: {
          min: 0, max: 100,
          title: { display: true, text: "👴 Old Head Score (Back of Baseball Card)", color: "#f59e0b", font: { weight: "bold" } },
          grid: { color: "rgba(255,255,255,0.06)" },
          ticks: { color: "#9ca3af" },
        },
        y: {
          min: 0, max: 100,
          title: { display: true, text: "🤓 Computer Nerd Score (Sabermetrics & Statcast)", color: "#06b6d4", font: { weight: "bold" } },
          grid: { color: "rgba(255,255,255,0.06)" },
          ticks: { color: "#9ca3af" },
        },
      },
    },
  });
}

function renderDisagreements() {
  const pool = DATASET.players.filter(p => DISAGREE_TYPE === "all" || p.player_type === DISAGREE_TYPE);
  const oldBias = [...pool].sort((a, b) => a.disagreement - b.disagreement).slice(0, 7);
  const nerdBias = [...pool].sort((a, b) => b.disagreement - a.disagreement).slice(0, 7);

  const rowHtml = (p, colorClass) => `
    <div class="bias-row">
      <div>
        <div class="bias-name">${p.name} <span class="bias-meta">(${p.team_abbr || p.team} ${p.position})</span></div>
        <div class="bias-meta">OH ${p.old_head_score} vs Nerd ${p.nerd_score} · ${p.archetype}</div>
        <div class="bias-meta">${keyStatLine(p)}</div>
      </div>
      <div class="bias-diff ${colorClass}">${fmtDiff(p.disagreement)}</div>
    </div>
  `;

  document.getElementById("old-bias-list").innerHTML = oldBias.map(p => rowHtml(p, "old-accent")).join("");
  document.getElementById("nerd-bias-list").innerHTML = nerdBias.map(p => rowHtml(p, "nerd-accent")).join("");
}

function populateShowdownSelects(defaultIdA = null, defaultIdB = null) {
  const pool = DATASET.players
    .filter(p => p.player_type === SHOWDOWN_TYPE)
    .sort((a, b) => a.name.localeCompare(b.name));

  const selA = document.getElementById("player-a-select");
  const selB = document.getElementById("player-b-select");
  const options = pool.map(p => `<option value="${p.id}">${p.name} (${p.team_abbr || p.team} ${p.position})</option>`).join("");
  selA.innerHTML = options;
  selB.innerHTML = options;

  if (defaultIdA && pool.some(p => p.id === defaultIdA)) {
    selA.value = String(defaultIdA);
  } else {
    // Pick a fun contrasting default pair
    const topOh = [...pool].sort((a, b) => b.old_head_score - a.old_head_score)[0];
    selA.value = String(topOh.id);
  }

  if (defaultIdB && pool.some(p => p.id === defaultIdB)) {
    selB.value = String(defaultIdB);
  } else {
    const topNerd = [...pool].sort((a, b) => b.nerd_score - a.nerd_score).find(p => String(p.id) !== selA.value) || pool[1];
    selB.value = String(topNerd.id);
  }

  renderShowdown();
}

function loadIntoShowdown(player) {
  SHOWDOWN_TYPE = player.player_type;
  document.querySelectorAll("#showdown-type .seg-btn").forEach(b => b.classList.toggle("active", b.dataset.type === SHOWDOWN_TYPE));
  populateShowdownSelects(player.id, null);
  document.getElementById("showdown-section").scrollIntoView({ behavior: "smooth" });
}

function renderShowdown() {
  const idA = Number(document.getElementById("player-a-select").value);
  const idB = Number(document.getElementById("player-b-select").value);
  const a = DATASET.players.find(p => p.id === idA);
  const b = DATASET.players.find(p => p.id === idB);
  if (!a || !b) return;

  const liveA = blendedScore(a);
  const liveB = blendedScore(b);
  const ohWin = a.old_head_score >= b.old_head_score ? a.name : b.name;
  const nerdWin = a.nerd_score >= b.nerd_score ? a.name : b.name;
  const liveWin = liveA >= liveB ? a.name : b.name;

  const card = (p, live) => `
    <div class="player-card">
      <h3>${p.name} <span class="bias-meta">(${p.team_abbr || p.team} ${p.position})</span></h3>
      <span class="arch-tag ${archClass(p.archetype)}">${p.archetype}</span>
      <div class="score-trio">
        <div class="score-box"><div class="lbl">Old Head</div><div class="val old-accent">${p.old_head_score}</div></div>
        <div class="score-box"><div class="lbl">Your Blend</div><div class="val">${live.toFixed(1)}</div></div>
        <div class="score-box"><div class="lbl">Nerd Ball</div><div class="val nerd-accent">${p.nerd_score}</div></div>
      </div>
      <div class="bias-meta">${keyStatLine(p)}</div>
    </div>
  `;

  document.getElementById("showdown-result").innerHTML = `
    <div class="showdown-grid">
      ${card(a, liveA)}
      ${card(b, liveB)}
    </div>
    <div class="verdict-banner">
      <div>👴 <strong>Old Head Winner:</strong> <span class="old-accent">${ohWin}</span></div>
      <div>🎚️ <strong>Your Slider (${Math.round(NERD_WEIGHT * 100)}% Nerd):</strong> <strong>${liveWin}</strong></div>
      <div>🤓 <strong>Computer Nerd Winner:</strong> <span class="nerd-accent">${nerdWin}</span></div>
    </div>
  `;
}

function renderClassicDebates() {
  const grid = document.getElementById("classic-grid");
  grid.innerHTML = DATASET.classic_debates.map(d => {
    const [p1, p2] = d.players;
    const badge = d.split_verdict
      ? '<span class="split-badge">SPLIT VERDICT</span>'
      : '<span class="agree-badge">CONSENSUS</span>';
    const pBox = (p) => `
      <div class="classic-p">
        <div class="pname">${p.name} <span class="bias-meta">(${p.team_abbr || p.team})</span></div>
        <div class="mono"><span class="old-accent">OH ${p.old_head_score}</span> · <span class="nerd-accent">Nerd ${p.nerd_score}</span></div>
        <div class="bias-meta" style="margin-top:4px">${keyStatLine(p)}</div>
      </div>
    `;
    return `
      <article class="classic-card">
        <div class="classic-top">
          <span class="bias-meta mono">${d.season} MLB</span>
          ${badge}
        </div>
        <h3>${d.title}</h3>
        <div class="classic-matchup">${pBox(p1)}${pBox(p2)}</div>
        <p class="classic-context">${d.context}</p>
        <div class="classic-verdict">
          <span>👴 Old Head: <strong class="old-accent">${d.old_head_winner}</strong></span>
          <span>🤓 Nerd: <strong class="nerd-accent">${d.nerd_winner}</strong></span>
        </div>
      </article>
    `;
  }).join("");
}

function populateTableFilters() {
  const positions = [...new Set(DATASET.players.map(p => p.position))].sort();
  const archetypes = [...new Set(DATASET.players.map(p => p.archetype))].sort();

  const posEl = document.getElementById("pos-filter");
  positions.forEach(pos => {
    const opt = document.createElement("option");
    opt.value = pos;
    opt.textContent = pos;
    posEl.appendChild(opt);
  });

  const archEl = document.getElementById("archetype-filter");
  archetypes.forEach(a => {
    const opt = document.createElement("option");
    opt.value = a;
    opt.textContent = a;
    archEl.appendChild(opt);
  });
}

function renderTable() {
  const q = document.getElementById("search-input").value.trim().toLowerCase();
  const typeF = document.getElementById("type-filter").value;
  const posF = document.getElementById("pos-filter").value;
  const archF = document.getElementById("archetype-filter").value;
  const sortF = document.getElementById("sort-select").value;

  let rows = DATASET.players
    .filter(p => typeF === "all" || p.player_type === typeF)
    .filter(p => posF === "all" || p.position === posF)
    .filter(p => archF === "all" || p.archetype === archF)
    .filter(p => !q || p.name.toLowerCase().includes(q) || (p.team || "").toLowerCase().includes(q) || (p.team_abbr || "").toLowerCase().includes(q))
    .map(p => ({ ...p, live: blendedScore(p) }));

  if (sortF === "blended") rows.sort((a, b) => b.live - a.live);
  else if (sortF === "old_head") rows.sort((a, b) => b.old_head_score - a.old_head_score);
  else if (sortF === "nerd") rows.sort((a, b) => b.nerd_score - a.nerd_score);
  else if (sortF === "diff_desc") rows.sort((a, b) => b.disagreement - a.disagreement);
  else if (sortF === "diff_asc") rows.sort((a, b) => a.disagreement - b.disagreement);

  document.getElementById("table-count").textContent = `Showing ${rows.length} of ${DATASET.meta.total_players} verified ${DATASET.meta.season} MLB players (${DATASET.meta.hitter_count} hitters, ${DATASET.meta.pitcher_count} pitchers).`;

  const tbody = document.getElementById("leaderboard-body");
  tbody.innerHTML = rows.slice(0, 150).map((p, idx) => `
    <tr>
      <td class="mono">${idx + 1}</td>
      <td><strong>${p.name}</strong> <span class="bias-meta">${p.team_abbr || p.team}</span></td>
      <td>${p.position}</td>
      <td class="mono"><strong>${p.live.toFixed(1)}</strong></td>
      <td class="mono old-accent">${p.old_head_score}</td>
      <td class="mono nerd-accent">${p.nerd_score}</td>
      <td class="mono ${p.disagreement >= 0 ? "nerd-accent" : "old-accent"}">${fmtDiff(p.disagreement)}</td>
      <td><span class="arch-tag ${archClass(p.archetype)}">${p.archetype}</span></td>
      <td class="bias-meta">${keyStatLine(p)}</td>
    </tr>
  `).join("");
}

function updatePhilosophy(pct) {
  NERD_WEIGHT = pct / 100;
  document.getElementById("philosophy-slider").value = String(pct);
  document.getElementById("slider-pct").textContent = `${pct}% Nerd`;
  document.getElementById("philosophy-label").textContent = philosophyLabel(pct);
  document.querySelectorAll(".preset-btn").forEach(b => b.classList.toggle("active", Number(b.dataset.val) === pct));
  renderLiveTop5();
  renderShowdown();
  renderTable();
}

async function init() {
  const resp = await fetch("data/mlb_players.json");
  DATASET = await resp.json();

  document.getElementById("season-badge").textContent =
    `REAL ${DATASET.meta.season} MLB + STATCAST DATA · ${DATASET.meta.total_players} VERIFIED PLAYERS`;

  populateTableFilters();
  renderScatter();
  renderDisagreements();
  populateShowdownSelects();
  renderClassicDebates();
  updatePhilosophy(50);

  document.getElementById("philosophy-slider").addEventListener("input", e => updatePhilosophy(Number(e.target.value)));
  document.querySelectorAll(".preset-btn").forEach(b => b.addEventListener("click", () => updatePhilosophy(Number(b.dataset.val))));

  document.querySelectorAll("#scatter-filter .seg-btn").forEach(b => b.addEventListener("click", () => {
    SCATTER_TYPE = b.dataset.type;
    document.querySelectorAll("#scatter-filter .seg-btn").forEach(x => x.classList.toggle("active", x === b));
    renderScatter();
  }));

  document.querySelectorAll("#disagree-filter .seg-btn").forEach(b => b.addEventListener("click", () => {
    DISAGREE_TYPE = b.dataset.type;
    document.querySelectorAll("#disagree-filter .seg-btn").forEach(x => x.classList.toggle("active", x === b));
    renderDisagreements();
  }));

  document.querySelectorAll("#showdown-type .seg-btn").forEach(b => b.addEventListener("click", () => {
    SHOWDOWN_TYPE = b.dataset.type;
    document.querySelectorAll("#showdown-type .seg-btn").forEach(x => x.classList.toggle("active", x === b));
    populateShowdownSelects();
  }));

  document.getElementById("player-a-select").addEventListener("change", renderShowdown);
  document.getElementById("player-b-select").addEventListener("change", renderShowdown);

  ["search-input", "type-filter", "pos-filter", "archetype-filter", "sort-select"].forEach(id => {
    document.getElementById(id).addEventListener("input", renderTable);
    document.getElementById(id).addEventListener("change", renderTable);
  });
}

init();
