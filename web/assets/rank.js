/* Rankings page */
(async function () {
  const [idx, findings] = await Promise.all([BB.load("index.json"), BB.load("findings.json").catch(() => null)]);
  const COMPS = idx.components;
  const DEF_W = Object.fromEntries(COMPS.map((c) => [c.key, c.weight]));
  const SHORT_LABEL = {
    predictive: "Predicts",
    resolution: "Separates",
    headroom: "Room",
    reliability: "Steady",
    unique: "New info",
    contamination: "Unleaked",
  };
  const PRESETS = [
    { key: "default", label: "Default", w: { ...DEF_W } },
    { key: "forecast", label: "Forecasting", w: { predictive: 0.45, resolution: 0.20, headroom: 0.15, reliability: 0.10, unique: 0.05, contamination: 0.05 } },
    { key: "clean", label: "Strict on leaks", w: { predictive: 0.15, resolution: 0.20, headroom: 0.15, reliability: 0.15, unique: 0.05, contamination: 0.30 } },
    { key: "equal", label: "Equal", w: Object.fromEntries(COMPS.map((c) => [c.key, 1 / COMPS.length])) },
  ];

  let W = { ...DEF_W };
  let pop = idx.pop_sizes[BB.pop] ? BB.pop : "frontier";
  let asOf = idx.snapshots[idx.snapshots.length - 1];
  let sortKey = "bb", sortDir = -1, q = "", cat = "", showAll = false, expanded = false;
  const PHONE_ROWS = 25;
  let history = null;

  // ---------------- stat strip + findings
  const c = idx.counts;
  document.getElementById("stats").innerHTML = [
    [c.benchmarks, "benchmarks"],
    [c.models.toLocaleString(), "models"],
    [c.scores.toLocaleString(), "scores"],
    [c.sources, "sources"],
  ].map(([v, l]) => `<span><b>${v}</b> ${l}</span>`).join("") + `<span>through <b>${BB.date(idx.data_through)}</b></span>`;

  // Each finding is a <details>: always open on wide screens, a tap-to-open row on phones.
  if (findings && findings.cards) {
    const box = document.getElementById("findings");
    box.innerHTML = findings.cards.map((f, i) =>
      `<details class="card${i === 0 ? " lead" : ""}"><summary class="card-head"><h2>${BB.esc(f.title)}</h2><div class="big">${BB.esc(f.value)}${f.unit ? ` <span class="unit">${BB.esc(f.unit)}</span>` : ""}</div>${BB.icons.chev}</summary><p>${f.text}</p></details>`).join("");
    const sync = () => box.querySelectorAll("details").forEach((d) => {
      d.open = !BB.phone.matches;
      d.firstElementChild.tabIndex = BB.phone.matches ? 0 : -1;
    });
    box.addEventListener("click", (e) => { if (!BB.phone.matches && e.target.closest("summary")) e.preventDefault(); });
    sync();
    BB.phone.addEventListener("change", sync);
  }

  // ---------------- controls
  BB.seg(document.getElementById("pop"), Object.keys(idx.pop_sizes).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => {
    pop = v; BB.pop = v; render();
  });

  const dateSel = document.getElementById("asof");
  dateSel.innerHTML = idx.snapshots.slice().reverse().map((s, i) =>
    `<option value="${s}">${i === 0 ? "Now (" + BB.date(s) + ")" : BB.date(s)}</option>`).join("");
  dateSel.addEventListener("change", async () => {
    asOf = dateSel.value;
    if (asOf !== idx.snapshots[idx.snapshots.length - 1] && !history) history = await BB.load("history.json");
    render();
  });

  const cats = [...new Set(idx.benchmarks.map((b) => b.category).filter(Boolean))].sort();
  const catSel = document.getElementById("cat");
  catSel.innerHTML = `<option value="">All</option>` +
    cats.map((k) => `<option value="${k}">${BB.CAT_LABEL[k] || k}</option>`).join("");
  catSel.addEventListener("change", () => { cat = catSel.value; render(); });

  const qInput = document.getElementById("q");
  qInput.addEventListener("input", (e) => { q = e.target.value.trim().toLowerCase(); render(); });

  const showAllCb = document.getElementById("showall");
  const showAllWrap = document.getElementById("showall-wrap");
  showAllCb.addEventListener("change", (e) => {
    showAll = e.target.checked;
    showAllWrap.classList.toggle("checked", showAll);
    render();
  });

  // phone: the secondary controls sit behind one button
  const fbtn = document.getElementById("fbtn"), filters = document.getElementById("filters");
  fbtn.addEventListener("click", () => {
    const open = filters.classList.toggle("open");
    fbtn.classList.toggle("active", open);
    fbtn.setAttribute("aria-expanded", open);
  });
  const moreBtn = document.getElementById("more");
  moreBtn.addEventListener("click", () => { expanded = true; render(); });
  BB.phone.addEventListener("change", () => render());

  // ---------------- weights drawer
  const drawer = document.getElementById("weights");
  const wbtn = document.getElementById("wbtn");
  const isDefault = () => COMPS.every((cp) => Math.abs(W[cp.key] - DEF_W[cp.key]) < 1e-6);
  const activePreset = () => {
    const tot = Object.values(W).reduce((a, b) => a + b, 0) || 1;
    for (const p of PRESETS) {
      const pt = Object.values(p.w).reduce((a, b) => a + b, 0) || 1;
      if (COMPS.every((cp) => Math.abs(W[cp.key] / tot - p.w[cp.key] / pt) < 0.012)) return p.key;
    }
    return null;
  };

  wbtn.addEventListener("click", () => {
    const open = drawer.classList.toggle("open");
    wbtn.classList.toggle("active", open);
    wbtn.setAttribute("aria-expanded", open);
  });

  function drawWeights() {
    const tot = Object.values(W).reduce((a, b) => a + b, 0) || 1;
    const ap = activePreset();
    wbtn.classList.toggle("custom", !isDefault());
    drawer.innerHTML = `<div class="drawer-head">
        <p class="drawer-note">Weights always add up to 100%. Rank ranges only show with the default weights.</p>
        <div class="presets">
          ${PRESETS.map((p) => `<button type="button" class="preset-btn${ap === p.key ? " on" : ""}" data-preset="${p.key}">${p.label}</button>`).join("")}
        </div>
      </div>
      <div class="wgrid">
        ${COMPS.map((cp) => {
          const pct = Math.round((100 * W[cp.key]) / tot);
          const raw = Math.round(W[cp.key] * 100);
          const fill = Math.min(100, (raw / 50) * 100);
          return `<div class="wrow">
            <label for="w-${cp.key}" title="${BB.esc(cp.desc)}">${cp.label}</label>
            <input id="w-${cp.key}" type="range" min="0" max="50" step="1" value="${raw}" data-k="${cp.key}" style="background:linear-gradient(90deg,var(--accent) ${fill}%,var(--grid) ${fill}%)">
            <span class="wv">${pct}%</span>
          </div>`;
        }).join("")}
      </div>`;

    drawer.querySelectorAll("input[type=range]").forEach((inp) => inp.addEventListener("input", () => {
      W[inp.dataset.k] = +inp.value / 100;
      const fill = Math.min(100, (+inp.value / 50) * 100);
      inp.style.background = `linear-gradient(90deg,var(--accent) ${fill}%,var(--grid) ${fill}%)`;
      const t = Object.values(W).reduce((a, b) => a + b, 0) || 1;
      drawer.querySelectorAll(".wrow").forEach((row) => {
        const i = row.querySelector("input");
        row.querySelector(".wv").textContent = Math.round((100 * W[i.dataset.k]) / t) + "%";
      });
      const apNow = activePreset();
      drawer.querySelectorAll(".preset-btn").forEach((b) => b.classList.toggle("on", b.dataset.preset === apNow));
      wbtn.classList.toggle("custom", !isDefault());
      render();
    }));

    drawer.querySelectorAll(".preset-btn").forEach((btn) => btn.addEventListener("click", () => {
      const p = PRESETS.find((x) => x.key === btn.dataset.preset);
      if (!p) return;
      W = { ...p.w };
      drawWeights();
      render();
    }));
  }
  drawWeights();

  function score(comp) {
    if (!comp) return null;
    const have = COMPS.filter((cp) => comp[cp.key] != null);
    if (have.length < 4 || comp.resolution == null) return null;
    const w = have.reduce((a, cp) => a + W[cp.key], 0);
    if (w <= 0) return null;
    return (100 * have.reduce((a, cp) => a + W[cp.key] * comp[cp.key], 0)) / w;
  }

  // ---------------- table columns + sorting
  const head = document.querySelector("#tbl thead tr");
  const COLS = [
    { k: "rank", l: "#", cls: "rk" },
    { k: "name", l: "Benchmark", cls: "nm" },
    { k: "cat", l: "Category", cls: "col-cat" },
    { k: "rel", l: "Released", cls: "col-rel" },
    { k: "bb", l: "BB score", cls: "col-bb" },
    ...COMPS.map((cp) => ({
      k: "c_" + cp.key,
      l: cp.label,
      short: SHORT_LABEL[cp.key] || cp.label,
      title: cp.desc,
      comp: cp.key,
      cls: "col-comp",
    })),
    { k: "status", l: "Status", cls: "col-status" },
    { k: "frontier", l: "Best score", cls: "col-num col-best", title: "Best score by any model in this group" },
    { k: "n", l: "Models", cls: "col-num col-models" },
  ];

  const tie = (s) => s.replace(/at the top|from leaks|top models/, (m) => m.replace(/ /g, "\u00a0")); // keep headers to three lines
  head.innerHTML = COLS.map((col) =>
    `<th data-k="${col.k}" class="${col.cls || ""}" title="${BB.esc(col.title || "")}"><span class="th-in"><span class="lg">${tie(col.l)}</span>${col.short ? `<span class="sm">${col.short}</span>` : ""}<span class="arr"></span></span></th>`
  ).join("");

  const msort = document.getElementById("msort");
  if (msort) {
    msort.innerHTML = COLS.filter((c) => c.k !== "rank").map((c) => `<option value="${c.k}">${c.l}</option>`).join("");
    msort.value = sortKey;
    msort.addEventListener("change", () => {
      sortKey = msort.value;
      sortDir = sortKey === "name" || sortKey === "cat" ? 1 : -1;
      render();
    });
  }

  head.addEventListener("click", (e) => {
    const th = e.target.closest("th"); if (!th) return;
    const k = th.dataset.k;
    if (sortKey === k) sortDir *= -1;
    else { sortKey = k; sortDir = k === "name" || k === "rank" || k === "cat" ? 1 : -1; }
    if (msort && k !== "rank") msort.value = sortKey;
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
    const nRanked = rows.filter((r) => r.bb != null).length;
    const nNull = rows.length - nRanked;
    document.getElementById("showall-n").textContent = nNull;
    if (!showAll) rows = rows.filter((r) => r.bb != null);
    if (cat) rows = rows.filter((r) => r.b.category === cat);
    if (q) rows = rows.filter((r) => (r.b.name + " " + r.b.bench_id + " " + (r.b.aliases || "")).toLowerCase().includes(q));

    const val = (r) => {
      if (sortKey === "name") return r.b.name.toLowerCase();
      if (sortKey === "cat") return BB.CAT_LABEL[r.b.category] || "zz";
      if (sortKey === "rel") return r.b.release_date || "";
      if (sortKey === "rank") return r.rank ?? 1e9;
      if (sortKey === "bb") return r.bb ?? -1;
      if (sortKey.startsWith("c_")) return r.c[sortKey.slice(2)] ?? -1;
      if (sortKey === "status") return { active: 2, "near-saturation": 1, saturated: 0 }[r.p.status] ?? -1;
      return r.p[sortKey] ?? -1;
    };
    rows.sort((a, b) => { const x = val(a), y = val(b); return x < y ? -sortDir : x > y ? sortDir : 0; });

    head.querySelectorAll("th").forEach((th) => {
      const on = th.dataset.k === sortKey;
      th.classList.toggle("sorted", on);
      th.setAttribute("aria-sort", on ? (sortDir > 0 ? "ascending" : "descending") : "none");
      th.querySelector(".arr").innerHTML = on ? (sortDir > 0 ? BB.icons.arrowUp : BB.icons.arrowDown) : BB.icons.sortIdle;
    });

    const showRR = isDefault() && asOf === idx.snapshots[idx.snapshots.length - 1];
    const tbody = document.querySelector("#tbl tbody");
    const total = rows.length;
    const cut = BB.phone.matches && !expanded && !q && !cat && total > PHONE_ROWS + 5;
    if (cut) rows = rows.slice(0, PHONE_ROWS);
    moreBtn.hidden = !cut;
    moreBtn.textContent = `Show all ${total}`;
    fbtn.classList.toggle("custom", !!cat || showAll || !isDefault() || !showRR || sortKey !== "bb");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="${COLS.length}" class="empty-cell">No benchmarks match the current filters. <button type="button" class="btn" id="clear-filters" style="margin-left:8px;vertical-align:middle">Reset filters</button></td></tr>`;
      const clr = document.getElementById("clear-filters");
      if (clr) clr.addEventListener("click", () => {
        q = ""; cat = ""; qInput.value = ""; catSel.value = ""; render();
      });
    } else {
      tbody.innerHTML = rows.map((r) => {
        const b = r.b, p = r.p;
        const grp = BB.group(b.category);
        const catLabel = BB.CAT_LABEL[b.category] || b.category || "Other";
        const yr = b.release_date ? BB.yr(b.release_date) : null;
        const rr = showRR && p.rank_range
          ? `<span class="rr" title="Where its rank lands 90% of the time when I vary the weights and measurements">${p.rank_range[0]}–${p.rank_range[1]}</span>`
          : "";
        const dot = `<span class="cat-dot" style="background:${grp.color}" aria-hidden="true"></span>`;
        return `<tr data-id="${BB.esc(b.bench_id)}">
          <td class="rk">${r.rank ?? "–"}</td>
          <td class="nm">
            <span class="m-rank">${r.rank ?? "–"}</span>
            <div><a href="${BB.benchUrl(b.bench_id)}" title="${BB.esc(b.name)}">${BB.esc(b.name)}</a>
            <div class="nm-meta">${dot}<span>${BB.esc(catLabel)}</span>${yr ? `<span aria-hidden="true">·</span><span>${yr}</span>` : ""}${p.status ? `<span class="m-status"><span aria-hidden="true">·</span>${BB.statusHtml(p.status)}</span>` : ""}</div></div>
          </td>
          <td class="col-cat">${dot}${BB.esc(catLabel)}</td>
          <td class="col-rel">${yr ?? `<span class="na">–</span>`}</td>
          <td class="col-bb">
            <div class="bbcell">
              <span class="v">${r.bb == null ? `<span class="na">–</span>` : Math.round(r.bb)}</span>
              ${r.bb == null ? `<span class="na un">unscored</span>` : BB.meter(r.bb / 100, "primary")}
              ${rr}
            </div>
          </td>
          ${COMPS.map((cp) => {
            const cv = r.c[cp.key];
            const t = BB.tier(cv);
            return `<td class="col-comp"><div class="compcell">
              <span class="v ${cv == null ? "na" : t}">${cv == null ? "–" : Math.round(100 * cv)}</span>
              ${BB.meter(cv, t)}
            </div></td>`;
          }).join("")}
          <td class="col-status">${BB.statusHtml(p.status)}</td>
          <td class="col-num col-best">${p.frontier == null ? `<span class="na">–</span>` : b.scale === "fraction" ? BB.pct(p.frontier, 1) : Math.round(p.frontier)}</td>
          <td class="col-num col-models">${p.n ?? `<span class="na">–</span>`}</td>
        </tr>`;
      }).join("");
    }

    const showing = (q || cat || showAll) ? `Showing <strong>${total}</strong> of ${nRanked} ranked · ` : `<strong>${nRanked}</strong> ranked · `;
    document.getElementById("popnote").innerHTML =
      `${showing}${BB.esc(idx.populations[pop])} · <strong>${idx.pop_sizes[pop].toLocaleString()}</strong> models` +
      (asOf !== idx.snapshots[idx.snapshots.length - 1] ? ` · as known on ${BB.date(asOf)}` : "");
  }

  const tbodyEl = document.querySelector("#tbl tbody");
  tbodyEl.addEventListener("click", (e) => {
    if (e.target.closest("a, button")) return;
    const tr = e.target.closest("tr[data-id]");
    if (tr) location.href = BB.benchUrl(tr.dataset.id);
  });
  render();
})();
