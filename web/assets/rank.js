/* Rankings page */
(async function () {
  const [idx, findings] = await Promise.all([BB.load("index.json"), BB.load("findings.json").catch(() => null)]);
  const COMPS = idx.components;
  const DEF_W = Object.fromEntries(COMPS.map((c) => [c.key, c.weight]));
  let W = { ...DEF_W };
  let pop = idx.pop_sizes[BB.pop] ? BB.pop : "frontier";
  let asOf = idx.snapshots[idx.snapshots.length - 1];
  let sortKey = "bb", sortDir = -1, q = "", cat = "", showAll = false;
  let history = null;

  // ---------------- stat strip + findings
  const c = idx.counts;
  document.getElementById("stats").innerHTML = [
    [c.benchmarks, "benchmarks scored"], [c.models.toLocaleString(), "models"], [c.scores.toLocaleString(), "scores"],
    [c.sources, "sources"], [BB.date(idx.data_through), "data through"],
  ].map(([v, l]) => `<div class="stat"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  if (findings && findings.cards) {
    document.getElementById("findings").innerHTML = findings.cards.map((f) =>
      `<div class="card"><h3>${BB.esc(f.title)}</h3><div class="big">${BB.esc(f.value)}</div><p>${f.text}</p></div>`).join("");
  }

  // ---------------- controls
  BB.seg(document.getElementById("pop"), Object.keys(idx.pop_sizes).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => {
    pop = v; BB.pop = v; render();
  });
  const dateSel = document.getElementById("asof");
  dateSel.innerHTML = idx.snapshots.slice().reverse().map((s, i) => `<option value="${s}">${i === 0 ? "Now (" + BB.date(s) + ")" : BB.date(s)}</option>`).join("");
  dateSel.addEventListener("change", async () => {
    asOf = dateSel.value;
    if (asOf !== idx.snapshots[idx.snapshots.length - 1] && !history) history = await BB.load("history.json");
    render();
  });
  const cats = [...new Set(idx.benchmarks.map((b) => b.category).filter(Boolean))].sort();
  const catSel = document.getElementById("cat");
  catSel.innerHTML = `<option value="">All categories</option>` + cats.map((k) => `<option value="${k}">${BB.CAT_LABEL[k] || k}</option>`).join("");
  catSel.addEventListener("change", () => { cat = catSel.value; render(); });
  document.getElementById("q").addEventListener("input", (e) => { q = e.target.value.toLowerCase(); render(); });
  document.getElementById("showall").addEventListener("change", (e) => { showAll = e.target.checked; render(); });

  // weights drawer
  const drawer = document.getElementById("weights");
  document.getElementById("wbtn").addEventListener("click", () => drawer.classList.toggle("open"));
  function drawWeights() {
    const tot = Object.values(W).reduce((a, b) => a + b, 0) || 1;
    drawer.innerHTML = `<div class="muted" style="font-size:13px;margin-bottom:6px">Weights renormalize to 100%. Rank ranges are shown only for the default weights.</div>` +
      COMPS.map((cp) => `<div class="wrow"><label title="${BB.esc(cp.desc)}">${cp.label}</label>
        <input type="range" min="0" max="50" step="1" value="${Math.round(W[cp.key] * 100)}" data-k="${cp.key}">
        <span class="wv">${Math.round((100 * W[cp.key]) / tot)}%</span></div>`).join("") +
      `<div style="margin-top:8px"><button class="btn" id="wreset">Reset to default</button></div>`;
    drawer.querySelectorAll("input").forEach((inp) => inp.addEventListener("input", () => {
      W[inp.dataset.k] = +inp.value / 100; drawWeights(); render();
    }));
    drawer.querySelector("#wreset").addEventListener("click", () => { W = { ...DEF_W }; drawWeights(); render(); });
  }
  drawWeights();
  const isDefault = () => COMPS.every((cp) => Math.abs(W[cp.key] - DEF_W[cp.key]) < 1e-9);

  function score(comp) {
    if (!comp) return null;
    const have = COMPS.filter((cp) => comp[cp.key] != null);
    if (have.length < 4 || (comp.predictive == null && comp.resolution == null)) return null;
    const w = have.reduce((a, cp) => a + W[cp.key], 0);
    if (w <= 0) return null;
    return (100 * have.reduce((a, cp) => a + W[cp.key] * comp[cp.key], 0)) / w;
  }

  // ---------------- table
  const head = document.querySelector("#tbl thead tr");
  const COLS = [
    { k: "rank", l: "#", cls: "rk" },
    { k: "name", l: "Benchmark" },
    { k: "bb", l: "BB score" },
    ...COMPS.map((cp) => ({ k: "c_" + cp.key, l: cp.label, title: cp.desc, comp: cp.key })),
    { k: "status", l: "Status", cls: "hide-sm" },
    { k: "frontier", l: "Best score", cls: "hide-sm", title: "Best score by any model in this population" },
    { k: "n", l: "Models", cls: "hide-sm" },
  ];
  head.innerHTML = COLS.map((col) => `<th data-k="${col.k}" class="${col.cls || ""}" title="${BB.esc(col.title || "")}">${col.l} <span class="arr"></span></th>`).join("");
  head.addEventListener("click", (e) => {
    const th = e.target.closest("th"); if (!th) return;
    const k = th.dataset.k;
    if (sortKey === k) sortDir *= -1; else { sortKey = k; sortDir = k === "name" || k === "rank" ? 1 : -1; }
    render();
  });

  function rowsNow() {
    const latest = asOf === idx.snapshots[idx.snapshots.length - 1];
    return idx.benchmarks.map((b) => {
      let p = b.pops[pop];
      if (!latest) {
        const h = history && history[pop] && history[pop][asOf] && history[pop][asOf][b.bench_id];
        p = h ? { c: h.c, bb: h.bb, frontier: h.fr, n: h.n, status: null } : null;
        if (p && b.release_date && b.release_date > asOf) p = null;
      }
      if (!p) return null;
      const r = { b, p, c: p.c || {} };
      r.bb = isDefault() && latest ? p.bb : score(p.c);
      return r;
    }).filter(Boolean);
  }

  function render() {
    let rows = rowsNow();
    rows.sort((a, b) => (b.bb ?? -1) - (a.bb ?? -1));
    rows.forEach((r, i) => (r.rank = r.bb == null ? null : i + 1));
    const nNull = rows.filter((r) => r.bb == null).length;
    document.getElementById("showall-n").textContent = nNull;
    if (!showAll) rows = rows.filter((r) => r.bb != null);
    if (cat) rows = rows.filter((r) => r.b.category === cat);
    if (q) rows = rows.filter((r) => (r.b.name + " " + r.b.bench_id + " " + (r.b.aliases || "")).toLowerCase().includes(q));
    const val = (r) => {
      if (sortKey === "name") return r.b.name.toLowerCase();
      if (sortKey === "rank") return r.rank ?? 1e9;
      if (sortKey === "bb") return r.bb ?? -1;
      if (sortKey.startsWith("c_")) return r.c[sortKey.slice(2)] ?? -1;
      if (sortKey === "status") return { active: 2, "near-saturation": 1, saturated: 0 }[r.p.status] ?? -1;
      return r.p[sortKey] ?? -1;
    };
    rows.sort((a, b) => { const x = val(a), y = val(b); return x < y ? -sortDir : x > y ? sortDir : 0; });
    head.querySelectorAll("th").forEach((th) => {
      th.classList.toggle("sorted", th.dataset.k === sortKey);
      th.querySelector(".arr").textContent = th.dataset.k === sortKey ? (sortDir > 0 ? "▲" : "▼") : "";
    });
    const showRR = isDefault() && asOf === idx.snapshots[idx.snapshots.length - 1];
    document.querySelector("#tbl tbody").innerHTML = rows.map((r) => {
      const b = r.b, p = r.p;
      const rr = showRR && p.rank_range ? `<span class="rr" title="90% range of rank under weight and measurement uncertainty">${p.rank_range[0]}–${p.rank_range[1]}</span>` : "";
      return `<tr data-id="${b.bench_id}">
        <td class="rk">${r.rank ?? ""}</td>
        <td class="nm"><a href="${BB.benchUrl(b.bench_id)}">${BB.esc(b.name)}</a><span class="sub">${BB.yr(b.release_date)}</span>
          <span class="chip" style="margin-left:6px">${BB.CAT_LABEL[b.category] || b.category || "–"}</span></td>
        <td><div class="bbcell"><span class="v">${r.bb == null ? "–" : Math.round(r.bb)}</span>${r.bb == null ? `<span class="na" style="font-size:12px">insufficient data</span>` : BB.meter(r.bb / 100)}${rr}</div></td>
        ${COMPS.map((cp) => `<td><div class="compcell"><span class="v">${r.c[cp.key] == null ? "–" : Math.round(100 * r.c[cp.key])}</span>${BB.meter(r.c[cp.key], "var(--seq-3)")}</div></td>`).join("")}
        <td class="hide-sm">${BB.statusHtml(p.status)}</td>
        <td class="hide-sm num">${p.frontier == null ? "–" : b.scale === "fraction" ? BB.pct(p.frontier, 1) : Math.round(p.frontier)}</td>
        <td class="hide-sm num">${p.n ?? "–"}</td></tr>`;
    }).join("") || `<tr><td colspan="${COLS.length}" class="muted" style="padding:20px">No benchmarks match.</td></tr>`;
    document.getElementById("popnote").textContent =
      `${idx.populations[pop]} · ${idx.pop_sizes[pop].toLocaleString()} models` + (asOf !== idx.snapshots[idx.snapshots.length - 1] ? ` · as known on ${BB.date(asOf)}` : "");
  }
  document.querySelector("#tbl tbody").addEventListener("click", (e) => {
    if (e.target.closest("a")) return;
    const tr = e.target.closest("tr[data-id]"); if (tr) location.href = BB.benchUrl(tr.dataset.id);
  });
  render();
})();
