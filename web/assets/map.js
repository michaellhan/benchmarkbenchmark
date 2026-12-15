/* Map page: forward validity vs unique signal, and the clustered correlation matrix */
(async function () {
  const [idx, mp] = await Promise.all([BB.load("index.json"), BB.load("map.json")]);
  const byId = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b]));
  let pop = mp[BB.pop] ? BB.pop : Object.keys(mp)[0];
  let xKey = "uniq", yKey = "pv", query = "";

  BB.seg(document.getElementById("pop"), Object.keys(mp).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });
  BB.seg(document.getElementById("xk"), [["uniq", "Something new today"], ["novelty", "Something new at release"]], xKey, (v) => { xKey = v; draw(); });
  BB.seg(document.getElementById("yk"), [["pv", "Adjusted for release date"], ["pv_raw", "Not adjusted"]], yKey, (v) => { yKey = v; draw(); });
  BB.groupLegend(document.getElementById("legend"));

  const findInput = document.getElementById("find-bench");
  if (findInput) findInput.addEventListener("input", (e) => { query = e.target.value.trim().toLowerCase(); scatter(); });

  const XL = {
    uniq: "Adds something new: how much of it other benchmarks can't predict",
    novelty: "New at release: how much the benchmarks that existed then couldn't predict",
  };

  function scatter() {
    const el = document.getElementById("scatter");
    el.innerHTML = "";
    const pts = idx.benchmarks.map((b) => ({ b, p: b.pops[pop] }))
      .filter((d) => d.p && d.p[xKey] != null && d.p[yKey] != null)
      .map((d) => ({ ...d, x: d.p[xKey], y: d.p[yKey], n: d.p.n || 1 }));
    document.getElementById("count").textContent = `${pts.length} benchmarks have both measures for this group of models`;
    if (!pts.length) { el.innerHTML = `<p class="muted">No benchmark has both measures for this group of models.</p>`; return; }

    const W = BB.width(el), narrow = W < 520, H = narrow ? 380 : Math.min(600, Math.max(420, W * 0.44)),
      mg = { l: narrow ? 52 : 54, r: narrow ? 10 : 22, t: 18, b: 42 };
    const x = d3.scaleLinear().domain([0, Math.max(0.3, d3.max(pts, (d) => d.x) * 1.06)]).range([mg.l, W - mg.r]);
    const y = d3.scaleLinear().domain([Math.min(0, d3.min(pts, (d) => d.y)), 1]).range([H - mg.b, mg.t]);
    const r = d3.scaleSqrt().domain([0, d3.max(pts, (d) => d.n)]).range(narrow ? [16, 130] : [34, 270]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);

    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "grid").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6).tickSize(-(H - mg.t - mg.b)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6));
    svg.append("text").attr("x", (mg.l + W - mg.r) / 2).attr("y", H - 8).attr("text-anchor", "middle").style("font-size", "11.5px").text(narrow ? XL[xKey].split(":")[0] : XL[xKey]);
    svg.append("text").attr("transform", `translate(${narrow ? 10 : 14},${(mg.t + H - mg.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").style("font-size", "11.5px").text("Predicts later benchmarks");

    // quadrant notes
    const xm = x.domain()[1];
    const qNote = (tx, ty, a, t) => svg.append("text").attr("class", "quad-label").attr("x", x(tx)).attr("y", y(ty)).attr("text-anchor", a).text(t);
    qNote(xm * 0.98, 0.96, "end", "new and predictive");
    qNote(xm * 0.015, 0.96, "start", narrow ? "repeats others" : "predictive but repeats others");
    qNote(xm * 0.98, y.domain()[0] + 0.04, "end", "new but not predictive");

    const matches = (d) => !query || (d.b.name + " " + d.b.bench_id + " " + (d.b.aliases || "")).toLowerCase().includes(query);
    const g = svg.append("g");

    g.selectAll("path.pt").data(pts.sort((a, b) => b.n - a.n)).join("path").attr("class", "pt")
      .attr("transform", (d) => `translate(${x(d.x)},${y(d.y)})`)
      .attr("d", (d) => BB.symbol(BB.group(d.b.category).shape, r(d.n)))
      .attr("fill", (d) => BB.group(d.b.category).color)
      .attr("fill-opacity", (d) => (query ? (matches(d) ? 0.95 : 0.14) : 0.82))
      .attr("stroke", (d) => (query && matches(d) ? "var(--ink)" : "var(--surface)"))
      .attr("stroke-width", (d) => (query && matches(d) ? 2 : 1.6))
      .style("cursor", "pointer")
      .on("mouseenter", function (ev, d) {
        d3.select(this).attr("stroke", "var(--ink)").attr("stroke-width", 2.2).attr("fill-opacity", 1);
      })
      .on("mousemove", (ev, d) => BB.showTip(
        `<b>${BB.esc(d.b.name)}</b><span class="tip-meta">${BB.CAT_LABEL[d.b.category] || ""} · ${BB.yr(d.b.release_date)} · ${d.n} models</span>
         <div class="tip-row"><span>Predicts later benchmarks</span><strong>${BB.f(d.y)}</strong></div>
         <div class="tip-row"><span>${xKey === "uniq" ? "Adds something new" : "New at release"}</span><strong>${BB.f(d.x)}</strong></div>
         ${d.p.bb != null ? `<div class="tip-row"><span>BB score</span><strong>${Math.round(d.p.bb)}</strong></div>` : ""}`, ev))
      .on("mouseleave", function (ev, d) {
        d3.select(this)
          .attr("stroke", query && matches(d) ? "var(--ink)" : "var(--surface)")
          .attr("stroke-width", query && matches(d) ? 2 : 1.6)
          .attr("fill-opacity", query ? (matches(d) ? 0.95 : 0.14) : 0.82);
        BB.hideTip();
      })
      .on("click", (ev, d) => (location.href = BB.benchUrl(d.b.bench_id)));

    // direct labels: matches when searching, else the extremes and the most-used, each placed only where it fits
    const order = query ? pts.filter(matches) : [
      ...[...pts].sort((a, b) => b.n - a.n).slice(0, 6),
      ...[...pts].sort((a, b) => b.y - a.y).slice(0, 6),
      ...[...pts].sort((a, b) => a.y - b.y).slice(0, 6),
      ...[...pts].sort((a, b) => b.n - a.n).slice(6, 60),
    ];
    const rad = (d) => Math.sqrt(r(d.n) / Math.PI) + 2;
    const boxes = pts.map((d) => [x(d.x) - rad(d), y(d.y) - rad(d), x(d.x) + rad(d), y(d.y) + rad(d)]);
    svg.selectAll(".quad-label").each(function () { const b = this.getBBox(); boxes.push([b.x, b.y, b.x + b.width, b.y + b.height]); });
    const hits = (b) => boxes.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]);
    const max = query ? 14 : narrow ? 9 : 30;
    let placed = 0;
    for (const d of new Set(order)) {
      if (placed >= max) break;
      const w = BB.textWidth(d.b.name, "500 11.5px IBM Plex Sans") + 2, cx = x(d.x), cy = y(d.y), k = rad(d) + 2;
      const spots = [["start", cx + k, cy + 4, cx + k], ["end", cx - k, cy + 4, cx - k - w], ["middle", cx, cy - k - 1, cx - w / 2], ["middle", cx, cy + k + 9, cx - w / 2]];
      const inside = (b) => b[0] > mg.l && b[2] < W - 2 && b[3] <= H - mg.b;
      let spot = spots.find((s) => { const b = [s[3], s[2] - 10, s[3] + w, s[2] + 3]; return inside(b) && !hits(b); });
      if (!spot && query) spot = spots.find((s) => inside([s[3], 0, s[3] + w, 0]));
      if (!spot) continue;
      boxes.push([spot[3], spot[2] - 10, spot[3] + w, spot[2] + 3]);
      svg.append("text").attr("class", "point-label").attr("x", spot[1]).attr("y", spot[2]).attr("text-anchor", spot[0]).text(d.b.name);
      placed++;
    }
  }

  // ---------------- clustered matrix: one canvas, so 80,000 cells stay quick and fit any width
  const sel = document.getElementById("near-sel");
  let pick = "gpqa_diamond";
  sel.addEventListener("change", () => { pick = sel.value; mark(); nearest(); });
  let grid = null;

  function heat() {
    const el = document.getElementById("heat");
    el.innerHTML = "";
    const m = mp[pop];
    if (!m) return;
    const order = m.order || m.ids.map((_, i) => i);
    const ids = order.map((i) => m.ids[i]);
    const n = ids.length, S = BB.width(el), cell = S / n, dpr = Math.max(2, devicePixelRatio || 1);
    const cv = document.createElement("canvas");
    cv.width = cv.height = Math.round(S * dpr);
    cv.style.width = cv.style.height = S + "px";
    cv.setAttribute("role", "img");
    cv.setAttribute("aria-label", `Ranking match between ${n} benchmarks, ordered so that similar ones sit together`);
    el.appendChild(cv);
    const cx = cv.getContext("2d"), px = cv.width / n;
    const col = d3.scaleLinear().domain([-1, 0, 1]).range([BB.cssVar("--div-neg"), BB.cssVar("--div-mid"), BB.cssVar("--div-pos")]);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
      const v = m.R[order[a]][order[b]];
      if (v == null) continue;
      const x0 = Math.round(b * px), y0 = Math.round(a * px);
      cx.fillStyle = col(v);
      cx.fillRect(x0, y0, Math.round((b + 1) * px) - x0, Math.round((a + 1) * px) - y0);
    }
    const bar = () => el.appendChild(Object.assign(document.createElement("div"), { className: "heat-cross" }));
    grid = { m, order, ids, n, S, cell, row: bar(), col: bar() };

    const at = (ev) => {
      const b = cv.getBoundingClientRect();
      const i = Math.floor((ev.clientY - b.top) / cell), j = Math.floor((ev.clientX - b.left) / cell);
      return i >= 0 && j >= 0 && i < n && j < n ? [i, j] : null;
    };
    const name = (i) => BB.esc(byId[ids[i]]?.name || ids[i]);
    const show = (ev) => {
      const c = at(ev);
      if (!c) return BB.hideTip();
      const v = m.R[order[c[0]]][order[c[1]]];
      BB.showTip(`<b>${name(c[0])}</b> × <b>${name(c[1])}</b>` + (v == null
        ? `<div class="tip-row" style="margin-top:4px"><span>Fewer than 8 shared models</span></div>`
        : `<div class="tip-row" style="margin-top:4px"><span>Ranking match</span><strong>${BB.f(v)}</strong></div>
           <div class="tip-row"><span>Shared models</span><strong>${m.N[order[c[0]]][order[c[1]]]}</strong></div>`), ev);
    };
    cv.addEventListener("mousemove", show);
    cv.addEventListener("mouseleave", () => BB.hideTip());
    cv.addEventListener("click", (ev) => { const c = at(ev); if (c) { pick = ids[c[0]]; sel.value = pick; mark(); nearest(); show(ev); } });

    if (!ids.includes(pick)) pick = ids[0];
    sel.innerHTML = ids.slice().sort((a, b) => (byId[a]?.name || a).localeCompare(byId[b]?.name || b))
      .map((id) => `<option value="${BB.esc(id)}">${BB.esc(byId[id]?.name || id)}</option>`).join("");
    sel.value = pick;
    mark(); nearest();
    document.getElementById("heat-legend").innerHTML =
      `<span>Reverse order <span class="grad-bar" aria-hidden="true"></span> Same order</span><span>Blank: fewer than 8 shared models</span>`;
  }

  // outline the chosen benchmark's row and column
  function mark() {
    const { ids, cell, S, row, col } = grid, i = ids.indexOf(pick), t = Math.max(cell, 3) + 2, o = i * cell + cell / 2 - t / 2;
    Object.assign(row.style, { display: "block", left: 0, top: o + "px", width: S + "px", height: t + "px" });
    Object.assign(col.style, { display: "block", top: 0, left: o + "px", height: S + "px", width: t + "px" });
  }

  function nearest() {
    const { m } = grid, i = m.ids.indexOf(pick);
    const rows = m.ids.map((id, j) => ({ id, v: m.R[i][j], n: m.N[i][j] })).filter((d, j) => j !== i && d.v != null)
      .sort((a, b) => b.v - a.v).slice(0, BB.phone.matches ? 6 : 12);
    document.getElementById("near").innerHTML = rows.length
      ? `<table class="mini"><thead><tr><th>Benchmark</th><th class="num">Match</th><th class="num">Shared models</th></tr></thead><tbody>${rows.map((d) =>
        `<tr><td><a href="${BB.benchUrl(d.id)}">${BB.esc(byId[d.id]?.name || d.id)}</a></td><td class="num">${BB.f(d.v)}</td><td class="num muted">${d.n}</td></tr>`).join("")}</tbody></table>`
      : `<p class="fine muted">No other benchmark shares at least 8 models with it here.</p>`;
  }

  function draw() { scatter(); heat(); }
  draw();
  BB.onResize(draw);
  addEventListener("bb-theme", draw);
})();
