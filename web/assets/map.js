/* Map page: forward validity vs unique signal, and the clustered correlation matrix */
(async function () {
  const [idx, mp] = await Promise.all([BB.load("index.json"), BB.load("map.json")]);
  const byId = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b]));
  let pop = mp[BB.pop] ? BB.pop : Object.keys(mp)[0];
  let xKey = "uniq", yKey = "pv";
  BB.seg(document.getElementById("pop"), Object.keys(mp).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });
  BB.seg(document.getElementById("xk"), [["uniq", "Unique signal now"], ["novelty", "Novelty at release"]], xKey, (v) => { xKey = v; draw(); });
  BB.seg(document.getElementById("yk"), [["pv", "Release date partialled"], ["pv_raw", "Raw ρ"]], yKey, (v) => { yKey = v; draw(); });
  BB.groupLegend(document.getElementById("legend"));
  const XL = { uniq: "Unique signal: share of reliable variance other benchmarks cannot predict", novelty: "Novelty at release: 1 − ρ when predicted from benchmarks that existed then" };

  function scatter() {
    const el = document.getElementById("scatter");
    el.innerHTML = "";
    const pts = idx.benchmarks.map((b) => ({ b, p: b.pops[pop] })).filter((d) => d.p && d.p[xKey] != null && d.p[yKey] != null)
      .map((d) => ({ ...d, x: d.p[xKey], y: d.p[yKey], n: d.p.n || 1 }));
    document.getElementById("count").textContent = `${pts.length} benchmarks have both measures in this population`;
    if (!pts.length) { el.innerHTML = `<p class="muted">No benchmark has both measures for this population.</p>`; return; }
    const W = BB.width(el), H = Math.min(560, Math.max(380, W * 0.6)), mg = { l: 52, r: 20, t: 16, b: 44 };
    const x = d3.scaleLinear().domain([0, Math.max(0.3, d3.max(pts, (d) => d.x) * 1.05)]).range([mg.l, W - mg.r]);
    const y = d3.scaleLinear().domain([Math.min(0, d3.min(pts, (d) => d.y)), 1]).range([H - mg.b, mg.t]);
    const r = d3.scaleSqrt().domain([0, d3.max(pts, (d) => d.n)]).range([30, 260]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "grid").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6).tickSize(-(H - mg.t - mg.b)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(d3.axisBottom(x).ticks(6));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6));
    svg.append("text").attr("x", (mg.l + W - mg.r) / 2).attr("y", H - 8).attr("text-anchor", "middle").text(XL[xKey]);
    svg.append("text").attr("transform", `translate(14,${(mg.t + H - mg.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").text("Forward validity: ρ with later benchmarks");
    // quadrant notes
    const xm = x.domain()[1], q = (tx, ty, a, t) => svg.append("text").attr("x", x(tx)).attr("y", y(ty)).attr("text-anchor", a).style("fill", "var(--ink-3)").style("font-style", "italic").text(t);
    q(xm * 0.98, 0.98, "end", "distinct and predictive");
    q(0.005, 0.98, "start", "predictive but redundant");
    q(xm * 0.98, y.domain()[0] + 0.03, "end", "distinct, not predictive");
    const g = svg.append("g");
    const sel = g.selectAll("path").data(pts.sort((a, b) => b.n - a.n)).join("path")
      .attr("transform", (d) => `translate(${x(d.x)},${y(d.y)})`).attr("d", (d) => BB.symbol(BB.group(d.b.category).shape, r(d.n)))
      .attr("fill", (d) => BB.group(d.b.category).color).attr("fill-opacity", 0.8).attr("stroke", "var(--surface)").attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("mousemove", (ev, d) => BB.showTip(`<b>${BB.esc(d.b.name)}</b> <span class="k">${BB.CAT_LABEL[d.b.category] || ""} · ${BB.yr(d.b.release_date)}</span><br>forward validity ${BB.f(d.y)}<br>${xKey === "uniq" ? "unique signal" : "novelty at release"} ${BB.f(d.x)}<br>${d.n} models${d.p.bb != null ? `<br>BB score ${Math.round(d.p.bb)}` : ""}`, ev))
      .on("mouseleave", BB.hideTip).on("click", (ev, d) => (location.href = BB.benchUrl(d.b.bench_id)));
    // selective direct labels: the extremes and the most-used benchmarks
    const lab = new Set();
    [...pts].sort((a, b) => b.x - a.x).slice(0, 4).forEach((d) => lab.add(d));
    [...pts].sort((a, b) => b.y - a.y).slice(0, 3).forEach((d) => lab.add(d));
    [...pts].sort((a, b) => a.y - b.y).slice(0, 3).forEach((d) => lab.add(d));
    [...pts].sort((a, b) => b.n - a.n).slice(0, 5).forEach((d) => lab.add(d));
    const placed = [];
    [...lab].forEach((d) => {
      let tx = x(d.x) + 8, ty = y(d.y) + 4;
      if (tx > W - 120) tx = x(d.x) - 8;
      while (placed.some((p) => Math.abs(p[0] - tx) < 70 && Math.abs(p[1] - ty) < 12)) ty += 12;
      placed.push([tx, ty]);
      svg.append("text").attr("x", tx).attr("y", ty).attr("text-anchor", tx < x(d.x) ? "end" : "start").style("fill", "var(--ink)").text(d.b.name);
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
    const W = BB.width(el), lab = Math.min(170, W * 0.28), cell = Math.max(4, Math.min(16, (W - lab - 10) / n));
    const H = lab + cell * n + 10;
    const svg = d3.select(el).append("svg").attr("width", lab + cell * n + 10).attr("height", H);
    const col = d3.scaleLinear().domain([-1, 0, 1]).range([getComputedStyle(document.body).getPropertyValue("--div-neg"), getComputedStyle(document.body).getPropertyValue("--div-mid"), getComputedStyle(document.body).getPropertyValue("--div-pos")]);
    const g = svg.append("g").attr("transform", `translate(${lab},${lab})`);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
      const v = m.R[order[a]][order[b]];
      if (v == null) continue;
      g.append("rect").attr("x", b * cell).attr("y", a * cell).attr("width", cell - (cell > 6 ? 1 : 0)).attr("height", cell - (cell > 6 ? 1 : 0))
        .attr("fill", col(v)).on("mousemove", (ev) => BB.showTip(`<b>${BB.esc(byId[ids[a]]?.name || ids[a])}</b> × <b>${BB.esc(byId[ids[b]]?.name || ids[b])}</b><br>Spearman ρ ${BB.f(v)} on ${m.N[order[a]][order[b]]} shared models`, ev))
        .on("mouseleave", BB.hideTip);
    }
    if (cell >= 8) {
      ids.forEach((id, i) => {
        const nm = byId[id]?.name || id;
        svg.append("text").attr("x", lab - 4).attr("y", lab + i * cell + cell / 2).attr("dy", "0.32em").attr("text-anchor", "end").style("font-size", Math.min(11, cell - 1) + "px").text(nm.length > 26 ? nm.slice(0, 25) + "…" : nm);
        svg.append("text").attr("transform", `translate(${lab + i * cell + cell / 2},${lab - 4}) rotate(-60)`).style("font-size", Math.min(11, cell - 1) + "px").text(nm.length > 26 ? nm.slice(0, 25) + "…" : nm);
      });
    }
    document.getElementById("heat-legend").innerHTML = `<span><i style="background:var(--div-neg)"></i>ρ = −1</span><span><i style="background:var(--div-mid);border:1px solid var(--rule)"></i>0</span><span><i style="background:var(--div-pos)"></i>+1</span><span>blank: fewer than 8 shared models</span>`;
  }

  function draw() { scatter(); heat(); }
  draw();
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(draw, 150); });
  addEventListener("bb-theme", draw);
})();
