/* Forecast page: can benchmarks that existed at time t predict model rankings on benchmarks released after t? */
(async function () {
  const [idx, tj] = await Promise.all([BB.load("index.json"), BB.load("temporal.json")]);
  const names = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b.name]));
  const nm = (b) => names[b] || b;
  let pop = tj[BB.pop] ? BB.pop : Object.keys(tj)[0];
  BB.seg(document.getElementById("pop"), Object.keys(tj).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });
  const SER = [
    { k: "few_shot_5", l: "Existing benchmarks + 5 calibration models", c: "var(--s1)" },
    { k: "zero_shot", l: "Existing benchmarks, general factor only", c: "var(--s2)" },
    { k: "baseline_release_date", l: "Baseline: newer model ranks higher", c: "var(--neutral)" },
  ];

  function boot(vals, n = 2000) {
    const v = vals.filter((x) => x != null);
    if (v.length < 3) return null;
    const mean = d3.mean(v);
    const bs = [];
    let s = 7;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) { let t = 0; for (let j = 0; j < v.length; j++) t += v[Math.floor(rnd() * v.length)]; bs.push(t / v.length); }
    bs.sort((a, b) => a - b);
    return { mean, lo: bs[Math.floor(0.025 * n)], hi: bs[Math.floor(0.975 * n)], n: v.length };
  }

  function draw() {
    const T = (tj[pop].targets || []).filter((t) => t.release_date);
    // summary
    const sm = SER.map((s) => ({ ...s, b: boot(T.map((t) => t[s.k])) }));
    const paired = T.filter((t) => t.few_shot_5 != null && t.baseline_release_date != null);
    const gain = boot(paired.map((t) => t.few_shot_5 - t.baseline_release_date));
    document.getElementById("summary").innerHTML = sm.map((s) => s.b ? `<div class="card"><h2>${s.l}</h2><div class="big">ρ = ${BB.f(s.b.mean)}</div>
      <p>95% CI ${BB.f(s.b.lo)}–${BB.f(s.b.hi)} across ${s.b.n} later benchmarks</p></div>` : "").join("") +
      (gain ? `<div class="card"><h2>Gain over the release-date baseline</h2><div class="big">${gain.mean >= 0 ? "+" : "−"}${Math.abs(gain.mean).toFixed(2)}</div><p>95% CI ${BB.f(gain.lo)} to ${BB.f(gain.hi)}, paired over ${gain.n} benchmarks</p></div>` : "");

    // per-target chart
    const el = document.getElementById("targets");
    el.innerHTML = "";
    if (!T.length) { el.innerHTML = `<p class="muted">No targets for this population.</p>`; }
    else {
      const W = BB.width(el), H = 360, mg = { l: 44, r: 16, t: 12, b: 30 };
      const dts = T.map((t) => new Date(t.release_date + "T00:00:00Z"));
      const x = d3.scaleUtc().domain(d3.extent(dts)).nice().range([mg.l, W - mg.r]);
      const ymin = Math.min(-0.2, d3.min(T, (t) => Math.min(...SER.map((s) => t[s.k] ?? 1))));
      const y = d3.scaleLinear().domain([ymin, 1]).nice().range([H - mg.b, mg.t]);
      const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
      svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
      svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(BB.timeAxis(x, W));
      svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6));
      svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)");
      SER.slice().reverse().forEach((s) => {
        const pts = T.map((t) => ({ t, d: new Date(t.release_date + "T00:00:00Z"), v: t[s.k] })).filter((p) => p.v != null).sort((a, b) => a.d - b.d);
        // rolling mean over 9 neighbouring targets
        const k = 4;
        const roll = pts.map((p, i) => ({ d: p.d, v: d3.mean(pts.slice(Math.max(0, i - k), i + k + 1), (q) => q.v) }));
        if (roll.length > 4) svg.append("path").datum(roll).attr("fill", "none").attr("stroke", s.c).attr("stroke-width", 2).attr("d", d3.line().curve(d3.curveMonotoneX).x((p) => x(p.d)).y((p) => y(p.v)));
        svg.append("g").selectAll("circle").data(pts).join("circle").attr("cx", (p) => x(p.d)).attr("cy", (p) => y(p.v)).attr("r", 3.5)
          .attr("fill", s.c).attr("fill-opacity", 0.55).attr("stroke", "var(--surface)").attr("stroke-width", 1)
          .on("mousemove", (ev, p) => BB.showTip(`<b>${BB.esc(nm(p.t.bench_id))}</b> <span class="k">released ${BB.date(p.t.release_date)}</span><br>${s.l}: ρ ${BB.f(p.v)}<br>${p.t.n} models · ${p.t.n_predictors} earlier benchmarks`, ev))
          .on("mouseleave", BB.hideTip).style("cursor", "pointer").on("click", (ev, p) => (location.href = BB.benchUrl(p.t.bench_id)));
      });
      document.getElementById("targets-legend").innerHTML = SER.map((s) => `<span><i style="background:${s.c}"></i>${s.l}</span>`).join("") + `<span><i class="ln" style="background:var(--ink-2)"></i>lines: rolling mean of 9</span>`;
    }

    // importance
    const imp = (tj[pop].importance || []).filter((d) => d.k >= 3).sort((a, b) => b.delta - a.delta);
    const el2 = document.getElementById("imp");
    el2.innerHTML = "";
    if (!imp.length) { el2.innerHTML = `<p class="muted">Not enough targets to estimate incremental value.</p>`; }
    else {
      const show = imp.length > 30 ? [...imp.slice(0, 22), null, ...imp.slice(-6)] : imp;
      const W = BB.width(el2), rowH = 19, mg = { l: Math.min(220, W * 0.4), r: 60, t: 22, b: 6 };
      const H = mg.t + mg.b + show.length * rowH;
      const vals = imp.flatMap((d) => [d.lo ?? d.delta, d.hi ?? d.delta]);
      const x = d3.scaleLinear().domain([Math.min(0, d3.min(vals)), Math.max(0.001, d3.max(vals))]).nice().range([mg.l, W - mg.r]);
      const svg = d3.select(el2).append("svg").attr("width", W).attr("height", H);
      svg.append("g").attr("class", "grid").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(5).tickSize(-(H - mg.t)).tickFormat(""));
      svg.append("g").attr("class", "axis").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(5));
      svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", mg.t - 6).attr("y2", H).attr("stroke", "var(--axis)");
      show.forEach((d, i) => {
        const yy = mg.t + i * rowH + rowH / 2;
        if (!d) { svg.append("text").attr("x", mg.l - 8).attr("y", yy).attr("dy", "0.32em").attr("text-anchor", "end").text("⋯"); return; }
        const g = svg.append("g").attr("transform", `translate(0,${yy})`);
        g.append("text").attr("x", mg.l - 8).attr("dy", "0.32em").attr("text-anchor", "end").text(nm(d.bench_id).length > 30 ? nm(d.bench_id).slice(0, 29) + "…" : nm(d.bench_id))
          .style("cursor", "pointer").on("click", () => (location.href = BB.benchUrl(d.bench_id)));
        if (d.lo != null) g.append("line").attr("x1", x(d.lo)).attr("x2", x(d.hi)).attr("stroke", "var(--seq-2)").attr("stroke-width", 2);
        const sig = d.lo != null && (d.lo > 0 || d.hi < 0);
        g.append("circle").attr("cx", x(d.delta)).attr("r", 4.5).attr("fill", sig ? "var(--seq-4)" : "var(--surface)").attr("stroke", "var(--seq-4)").attr("stroke-width", 2);
        g.append("text").attr("x", W - mg.r + 6).attr("dy", "0.32em").text(`${d.k} targets`);
        g.append("rect").attr("y", -rowH / 2).attr("width", W).attr("height", rowH).attr("fill", "transparent")
          .on("mousemove", (ev) => BB.showTip(`<b>${BB.esc(nm(d.bench_id))}</b><br>Removing it changes forecast ρ by ${(-d.delta).toFixed(3)} on average<br>95% CI of its contribution ${BB.f(d.lo, 3)} to ${BB.f(d.hi, 3)}<br>over ${d.k} later benchmarks`, ev))
          .on("mouseleave", BB.hideTip);
      });
    }
    // table
    document.querySelector("#ttable tbody").innerHTML = T.slice().sort((a, b) => (a.release_date < b.release_date ? 1 : -1)).map((t) =>
      `<tr><td><a href="${BB.benchUrl(t.bench_id)}">${BB.esc(nm(t.bench_id))}</a></td><td>${BB.date(t.release_date)}</td><td class="num">${t.n}</td><td class="num">${t.n_predictors}</td>
       <td class="num">${BB.f(t.zero_shot)}</td><td class="num">${BB.f(t.few_shot_5)}</td><td class="num">${BB.f(t.few_shot_10)}</td><td class="num">${BB.f(t.baseline_release_date)}</td></tr>`).join("");
  }
  draw();
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(draw, 150); });
  addEventListener("bb-theme", draw);
})();
