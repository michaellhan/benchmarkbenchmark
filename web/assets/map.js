/* Map page: forward validity vs unique signal, and the clustered correlation matrix */
(async function () {
  const [idx, mp] = await Promise.all([BB.load("index.json"), BB.load("map.json")]);
  const byId = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b]));
  let pop = mp[BB.pop] ? BB.pop : Object.keys(mp)[0];
  let xKey = "uniq", yKey = "pv", query = "";

  BB.seg(document.getElementById("pop"), Object.keys(mp).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });
  BB.seg(document.getElementById("xk"), [["uniq", "Unique signal now"], ["novelty", "Novelty at release"]], xKey, (v) => { xKey = v; draw(); });
  BB.seg(document.getElementById("yk"), [["pv", "Release date partialled"], ["pv_raw", "Raw ρ"]], yKey, (v) => { yKey = v; draw(); });
  BB.groupLegend(document.getElementById("legend"));

  const findInput = document.getElementById("find-bench");
  if (findInput) findInput.addEventListener("input", (e) => { query = e.target.value.trim().toLowerCase(); scatter(); });

  const XL = {
    uniq: "Unique signal: share of reliable variance other benchmarks cannot predict",
    novelty: "Novelty at release: 1 − ρ when predicted from benchmarks that existed then",
  };

  function scatter() {
    const el = document.getElementById("scatter");
    el.innerHTML = "";
    const pts = idx.benchmarks.map((b) => ({ b, p: b.pops[pop] }))
      .filter((d) => d.p && d.p[xKey] != null && d.p[yKey] != null)
      .map((d) => ({ ...d, x: d.p[xKey], y: d.p[yKey], n: d.p.n || 1 }));
    document.getElementById("count").textContent = `${pts.length} benchmarks have both measures in this population`;
    if (!pts.length) { el.innerHTML = `<p class="muted">No benchmark has both measures for this population.</p>`; return; }

    const W = BB.width(el), H = Math.min(560, Math.max(380, W * 0.56)), mg = { l: 54, r: 22, t: 18, b: 46 };
    const x = d3.scaleLinear().domain([0, Math.max(0.3, d3.max(pts, (d) => d.x) * 1.06)]).range([mg.l, W - mg.r]);
    const y = d3.scaleLinear().domain([Math.min(0, d3.min(pts, (d) => d.y)), 1]).range([H - mg.b, mg.t]);
    const r = d3.scaleSqrt().domain([0, d3.max(pts, (d) => d.n)]).range([34, 270]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);

    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "grid").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6).tickSize(-(H - mg.t - mg.b)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6));
    svg.append("text").attr("x", (mg.l + W - mg.r) / 2).attr("y", H - 8).attr("text-anchor", "middle").style("font-size", "11.5px").text(XL[xKey]);
    svg.append("text").attr("transform", `translate(14,${(mg.t + H - mg.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").style("font-size", "11.5px").text("Forward validity: ρ with later benchmarks");

    // quadrant notes
    const xm = x.domain()[1];
    const qNote = (tx, ty, a, t) => svg.append("text").attr("class", "quad-label").attr("x", x(tx)).attr("y", y(ty)).attr("text-anchor", a).text(t);
    qNote(xm * 0.98, 0.96, "end", "distinct and predictive");
    qNote(xm * 0.015, 0.96, "start", "predictive but redundant");
    qNote(xm * 0.98, y.domain()[0] + 0.04, "end", "distinct, not predictive");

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
         <div class="tip-row"><span>Forward validity</span><strong>${BB.f(d.y)}</strong></div>
         <div class="tip-row"><span>${xKey === "uniq" ? "Unique signal" : "Novelty at release"}</span><strong>${BB.f(d.x)}</strong></div>
         ${d.p.bb != null ? `<div class="tip-row"><span>BB score</span><strong>${Math.round(d.p.bb)}</strong></div>` : ""}`, ev))
      .on("mouseleave", function (ev, d) {
        d3.select(this)
          .attr("stroke", query && matches(d) ? "var(--ink)" : "var(--surface)")
          .attr("stroke-width", query && matches(d) ? 2 : 1.6)
          .attr("fill-opacity", query ? (matches(d) ? 0.95 : 0.14) : 0.82);
        BB.hideTip();
      })
      .on("click", (ev, d) => (location.href = BB.benchUrl(d.b.bench_id)));

    // direct labels: matched items if searching, else extremes + most-used
    const lab = new Set();
    if (query) {
      pts.filter(matches).slice(0, 14).forEach((d) => lab.add(d));
    } else {
      [...pts].sort((a, b) => b.x - a.x).slice(0, 4).forEach((d) => lab.add(d));
      [...pts].sort((a, b) => b.y - a.y).slice(0, 3).forEach((d) => lab.add(d));
      [...pts].sort((a, b) => a.y - b.y).slice(0, 3).forEach((d) => lab.add(d));
      [...pts].sort((a, b) => b.n - a.n).slice(0, 5).forEach((d) => lab.add(d));
    }
    const placed = [];
    [...lab].forEach((d) => {
      let tx = x(d.x) + 9, ty = y(d.y) + 4;
      const rightSide = tx > W - 140;
      if (rightSide) tx = x(d.x) - 9;
      while (placed.some((p) => Math.abs(p[0] - tx) < 82 && Math.abs(p[1] - ty) < 13)) ty += 13;
      placed.push([tx, ty]);
      svg.append("text").attr("class", "point-label").attr("x", tx).attr("y", ty)
        .attr("text-anchor", rightSide ? "end" : "start").text(d.b.name);
    });
  }

  function heat() {
    const el = document.getElementById("heat");
    el.innerHTML = "";
    const m = mp[pop];
    if (!m) return;
    const order = m.order || m.ids.map((_, i) => i);
    const ids = order.map((i) => m.ids[i]);
    const n = ids.length;
    const W = BB.width(el);
    const showLabels = (W - Math.min(176, W * 0.28) - 12) / n >= 8;
    const lab = showLabels ? Math.min(176, W * 0.28) : 8;
    const cell = Math.max(5, Math.min(16, (W - lab - 12) / n));
    const H = lab + cell * n + 12;
    const svg = d3.select(el).append("svg").attr("width", lab + cell * n + 12).attr("height", H);
    const col = d3.scaleLinear().domain([-1, 0, 1]).range([BB.cssVar("--div-neg"), BB.cssVar("--div-mid"), BB.cssVar("--div-pos")]);
    const g = svg.append("g").attr("transform", `translate(${lab},${lab})`);

    const hlRow = g.append("rect").attr("x", 0).attr("width", cell * n).attr("height", cell).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 1).style("display", "none").style("pointer-events", "none");
    const hlCol = g.append("rect").attr("y", 0).attr("width", cell).attr("height", cell * n).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 1).style("display", "none").style("pointer-events", "none");

    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
      const v = m.R[order[a]][order[b]];
      if (v == null) continue;
      g.append("rect")
        .attr("x", b * cell).attr("y", a * cell)
        .attr("width", cell - (cell > 6 ? 1 : 0)).attr("height", cell - (cell > 6 ? 1 : 0))
        .attr("rx", cell > 9 ? 1.5 : 0)
        .attr("fill", col(v))
        .on("mousemove", (ev) => {
          hlRow.attr("y", a * cell).style("display", null);
          hlCol.attr("x", b * cell).style("display", null);
          BB.showTip(
            `<b>${BB.esc(byId[ids[a]]?.name || ids[a])}</b> × <b>${BB.esc(byId[ids[b]]?.name || ids[b])}</b>
             <div class="tip-row" style="margin-top:4px"><span>Spearman ρ</span><strong>${BB.f(v)}</strong></div>
             <div class="tip-row"><span>Shared models</span><strong>${m.N[order[a]][order[b]]}</strong></div>`, ev);
        })
        .on("mouseleave", () => { hlRow.style("display", "none"); hlCol.style("display", "none"); BB.hideTip(); });
    }
    hlRow.raise(); hlCol.raise();

    if (showLabels) {
      ids.forEach((id, i) => {
        const nm = byId[id]?.name || id;
        const short = nm.length > 26 ? nm.slice(0, 25) + "…" : nm;
        svg.append("text").attr("x", lab - 5).attr("y", lab + i * cell + cell / 2).attr("dy", "0.32em").attr("text-anchor", "end")
          .style("font-size", Math.min(11, cell - 1) + "px").style("cursor", "pointer")
          .on("click", () => (location.href = BB.benchUrl(id))).text(short);
        svg.append("text").attr("transform", `translate(${lab + i * cell + cell / 2},${lab - 5}) rotate(-58)`)
          .style("font-size", Math.min(11, cell - 1) + "px").style("cursor", "pointer")
          .on("click", () => (location.href = BB.benchUrl(id))).text(short);
      });
    }
    document.getElementById("heat-legend").innerHTML =
      `<span>ρ = −1</span><span class="grad-bar" aria-hidden="true"></span><span>+1</span><span class="muted">· blank: fewer than 8 shared models</span>`;
  }

  function draw() { scatter(); heat(); }
  draw();
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(draw, 150); });
  addEventListener("bb-theme", draw);
})();
