/* Forecast page: can benchmarks that existed at time t predict model rankings on benchmarks released after t? */
(async function () {
  const [idx, tj] = await Promise.all([BB.load("index.json"), BB.load("temporal.json")]);
  const names = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b.name]));
  const nm = (b) => names[b] || b;
  let pop = tj[BB.pop] ? BB.pop : Object.keys(tj)[0];
  let sortKey = "release_date", sortDir = -1, expanded = false;
  const ROWS = 20;

  BB.seg(document.getElementById("pop"), Object.keys(tj).map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => {
    pop = v; BB.pop = v; draw();
  });

  const SER = [
    { k: "few_shot_5", l: "Old benchmarks + 5 known scores", c: "var(--s1)" },
    { k: "zero_shot", l: "Old benchmarks only", c: "var(--s2)" },
    { k: "baseline_release_date", l: "Release date only", c: "var(--neutral)" },
  ];

  const TCOLS = [
    { k: "name", l: "Benchmark", cls: "nm" },
    { k: "release_date", l: "Released", cls: "opt" },
    { k: "n", l: "Models", cls: "col-num opt" },
    { k: "n_predictors", l: "Old benchmarks used", cls: "col-num opt" },
    { k: "zero_shot", l: "Old benchmarks", cls: "col-num" },
    { k: "few_shot_5", l: "+5 known scores", cls: "col-num" },
    { k: "few_shot_10", l: "+10 known scores", cls: "col-num opt" },
    { k: "baseline_release_date", l: "Release date", cls: "col-num" },
  ];
  const theadRow = document.querySelector("#ttable thead tr");
  theadRow.innerHTML = TCOLS.map((c) =>
    `<th data-k="${c.k}" class="${c.cls || ""}"><span class="th-in"><span>${c.l}</span><span class="arr"></span></span></th>`).join("");
  theadRow.addEventListener("click", (e) => {
    const th = e.target.closest("th"); if (!th) return;
    const k = th.dataset.k;
    if (sortKey === k) sortDir *= -1;
    else { sortKey = k; sortDir = k === "name" ? 1 : -1; }
    renderTable();
  });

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

  let currentT = [];
  function renderTable() {
    const T = currentT;
    const val = (t) => sortKey === "name" ? nm(t.bench_id).toLowerCase() : (t[sortKey] ?? -99);
    const sorted = T.slice().sort((a, b) => {
      const x = val(a), y = val(b);
      return x < y ? -sortDir : x > y ? sortDir : 0;
    });
    theadRow.querySelectorAll("th").forEach((th) => {
      const on = th.dataset.k === sortKey;
      th.classList.toggle("sorted", on);
      th.setAttribute("aria-sort", on ? (sortDir > 0 ? "ascending" : "descending") : "none");
      th.querySelector(".arr").innerHTML = on ? (sortDir > 0 ? BB.icons.arrowUp : BB.icons.arrowDown) : BB.icons.sortIdle;
    });
    document.getElementById("tcount").innerHTML = `<strong>${T.length}</strong> benchmarks. 1 means the guess got the order exactly right, 0 is no better than shuffling.`;
    const more = document.getElementById("more");
    more.hidden = expanded || T.length <= ROWS + 5;
    more.textContent = `Show all ${T.length}`;
    document.querySelector("#ttable tbody").innerHTML = (more.hidden ? sorted : sorted.slice(0, ROWS)).map((t) => {
      const beats = t.few_shot_5 != null && t.baseline_release_date != null && t.few_shot_5 > t.baseline_release_date;
      return `<tr data-id="${BB.esc(t.bench_id)}">
        <td class="nm"><a href="${BB.benchUrl(t.bench_id)}" title="${BB.esc(nm(t.bench_id))}">${BB.esc(nm(t.bench_id))}</a><div class="nm-meta">${BB.date(t.release_date)} · ${t.n} models</div></td>
        <td class="muted opt">${BB.date(t.release_date)}</td>
        <td class="col-num opt">${t.n}</td>
        <td class="col-num opt">${t.n_predictors}</td>
        <td class="col-num">${BB.f(t.zero_shot)}</td>
        <td class="col-num ${beats ? "delta-pos" : ""}">${BB.f(t.few_shot_5)}</td>
        <td class="col-num opt">${BB.f(t.few_shot_10)}</td>
        <td class="col-num">${BB.f(t.baseline_release_date)}</td>
      </tr>`;
    }).join("");
  }

  document.getElementById("more").addEventListener("click", () => { expanded = true; renderTable(); });
  document.querySelector("#ttable tbody").addEventListener("click", (e) => {
    if (e.target.closest("a")) return;
    const tr = e.target.closest("tr[data-id]");
    if (tr) location.href = BB.benchUrl(tr.dataset.id);
  });

  function draw() {
    const T = (tj[pop].targets || []).filter((t) => t.release_date);
    currentT = T;

    // summary ledger
    const sm = SER.map((s) => ({ ...s, b: boot(T.map((t) => t[s.k])) }));
    const paired = T.filter((t) => t.zero_shot != null && t.baseline_release_date != null);
    const dateWins = paired.filter((t) => t.baseline_release_date > t.zero_shot).length;
    const oldWins = paired.filter((t) => t.zero_shot > t.baseline_release_date).length;
    const who = { frontier: "frontier models", open: "open-weights models", all: "all models" }[pop] || "models";
    document.getElementById("summary").innerHTML =
      (paired.length ? `<div class="card lead">
        <div class="card-head"><h2>${dateWins > oldWins ? "Release date beats old benchmarks" : oldWins > dateWins ? "Old benchmarks beat release date" : "Release date ties old benchmarks"}</h2>
        <div class="big">${Math.max(dateWins, oldWins)} of ${paired.length}</div></div>
        <p>${dateWins === oldWins ? `new benchmarks went to each, for guessing how ${who} would rank` : `new benchmarks where it was better at guessing how ${who} would rank`}</p>
      </div>` : "") +
      sm.map((s) => s.b ? `<div class="card">
        <div class="card-head"><h2><span class="series-dot" style="background:${s.c}"></span>${s.l}</h2>
        <div class="big">${BB.f(s.b.mean)} <span class="unit">out of 1</span></div></div>
        <p>average match with the real ranking, where 0 is no better than shuffling (95% range ${BB.f(s.b.lo)} to ${BB.f(s.b.hi)})</p>
      </div>` : "").join("");

    // per-target chart
    const el = document.getElementById("targets");
    el.innerHTML = "";
    if (!T.length) {
      el.innerHTML = `<p class="muted">No benchmarks to predict for this group.</p>`;
    } else {
      const W = BB.width(el), H = innerWidth >= 1080 ? 600 : W < 520 ? 300 : 400, mg = { l: 38, r: 10, t: 10, b: 26 };
      const dot = W < 520 ? 2.6 : 3.8;
      const dts = T.map((t) => new Date(t.release_date + "T00:00:00Z"));
      const x = d3.scaleUtc().domain(d3.extent(dts)).nice().range([mg.l, W - mg.r]);
      const ymin = Math.min(-0.2, d3.min(T, (t) => Math.min(...SER.map((s) => t[s.k] ?? 1))));
      const y = d3.scaleLinear().domain([ymin, 1]).nice().range([H - mg.b, mg.t]);
      const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
      svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
      svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(BB.timeAxis(x, W));
      svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6));
      svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)").attr("stroke-width", 1.2);
      SER.slice().reverse().forEach((s) => {
        const pts = T.map((t) => ({ t, d: new Date(t.release_date + "T00:00:00Z"), v: t[s.k] })).filter((p) => p.v != null).sort((a, b) => a.d - b.d);
        const k = 4;
        const roll = pts.map((p, i) => ({ d: p.d, v: d3.mean(pts.slice(Math.max(0, i - k), i + k + 1), (q) => q.v) }));
        if (roll.length > 4) {
          svg.append("path").datum(roll).attr("fill", "none").attr("stroke", s.c).attr("stroke-width", 2.2)
            .attr("d", d3.line().curve(d3.curveMonotoneX).x((p) => x(p.d)).y((p) => y(p.v)));
        }
        svg.append("g").selectAll("circle").data(pts).join("circle")
          .attr("cx", (p) => x(p.d)).attr("cy", (p) => y(p.v)).attr("r", dot)
          .attr("fill", s.c).attr("fill-opacity", 0.62).attr("stroke", "var(--surface)").attr("stroke-width", 1.2)
          .style("cursor", "pointer")
          .on("mouseenter", function () { d3.select(this).attr("r", 6).attr("fill-opacity", 1); })
          .on("mousemove", (ev, p) => BB.showTip(
            `<b>${BB.esc(nm(p.t.bench_id))}</b><span class="tip-meta">Released ${BB.date(p.t.release_date)} · ${p.t.n} models · ${p.t.n_predictors} old benchmarks used</span>
             <div class="tip-row"><span>${s.l}</span><strong>${BB.f(p.v)}</strong></div>`, ev))
          .on("mouseleave", function () { d3.select(this).attr("r", dot).attr("fill-opacity", 0.62); BB.hideTip(); })
          .on("click", (ev, p) => (location.href = BB.benchUrl(p.t.bench_id)));
      });
      document.getElementById("targets-legend").innerHTML =
        SER.map((s) => `<span><i style="background:${s.c}"></i>${s.l}</span>`).join("") +
        `<span><i class="ln" style="background:var(--ink-2)"></i>Average of 9 neighbors</span>`;
    }

    // importance chart
    const imp = (tj[pop].importance || []).filter((d) => d.k >= 3).sort((a, b) => b.delta - a.delta);
    const el2 = document.getElementById("imp");
    el2.innerHTML = "";
    if (!imp.length) {
      el2.innerHTML = `<p class="muted">Not enough benchmarks to tell which ones helped.</p>`;
    } else {
      const show = imp.length > 30 ? [...imp.slice(0, 22), null, ...imp.slice(-6)] : imp;
      const W = BB.width(el2), narrow = W < 560, rowH = 22, mg = { l: Math.min(200, Math.round(W * 0.42)), r: 56, t: 24, b: 4 };
      const H = mg.t + mg.b + show.length * rowH;
      const vals = imp.flatMap((d) => [d.lo ?? d.delta, d.hi ?? d.delta]);
      const x = d3.scaleLinear().domain([Math.min(0, d3.min(vals)), Math.max(0.001, d3.max(vals))]).nice().range([mg.l, W - mg.r]);
      const svg = d3.select(el2).append("svg").attr("width", W).attr("height", H);
      svg.append("g").attr("class", "grid").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(narrow ? 3 : 5).tickSize(-(H - mg.t)).tickFormat(""));
      svg.append("g").attr("class", "axis").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(narrow ? 3 : 5));
      svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", mg.t - 6).attr("y2", H).attr("stroke", "var(--axis)").attr("stroke-width", 1.2);
      svg.append("text").attr("x", W).attr("y", mg.t - 13).attr("text-anchor", "end").text("used for");
      show.forEach((d, i) => {
        const yy = mg.t + i * rowH + rowH / 2;
        if (!d) { svg.append("text").attr("x", mg.l - 10).attr("y", yy).attr("dy", "0.32em").attr("text-anchor", "end").text("⋯"); return; }
        const g = svg.append("g").attr("transform", `translate(0,${yy})`).style("cursor", "pointer");
        const bg = g.append("rect").attr("x", 0).attr("y", -rowH / 2).attr("width", W).attr("height", rowH).attr("rx", 4).attr("fill", "transparent");
        g.append("text").attr("x", mg.l - 10).attr("dy", "0.32em").attr("text-anchor", "end")
          .style("fill", "var(--ink)").style("font-size", "11.5px")
          .text(BB.fit(nm(d.bench_id), mg.l - 12, 6.3));
        if (d.lo != null) g.append("line").attr("x1", x(d.lo)).attr("x2", x(d.hi)).attr("stroke", "var(--seq-2)").attr("stroke-width", 2.2).attr("stroke-linecap", "round");
        const sig = d.lo != null && (d.lo > 0 || d.hi < 0);
        g.append("circle").attr("cx", x(d.delta)).attr("r", 4.5)
          .attr("fill", sig ? "var(--accent)" : "var(--surface)").attr("stroke", "var(--accent)").attr("stroke-width", 2);
        g.append("text").attr("x", W).attr("text-anchor", "end").attr("dy", "0.32em").style("font-family", "var(--mono)").style("font-size", "10.5px").text(d.k);
        g.on("mouseenter", () => bg.attr("fill", "var(--wash)"))
          .on("mousemove", (ev) => BB.showTip(
            `<b>${BB.esc(nm(d.bench_id))}</b><span class="tip-meta">Checked on ${d.k} later benchmarks</span>
             <div class="tip-row"><span>Change in match without it</span><strong>${BB.f(-d.delta, 3)}</strong></div>
             <div class="tip-row"><span>95% range of the help</span><strong>${BB.f(d.lo, 3)} to ${BB.f(d.hi, 3)}</strong></div>`, ev))
          .on("mouseleave", () => { bg.attr("fill", "transparent"); BB.hideTip(); })
          .on("click", () => (location.href = BB.benchUrl(d.bench_id)));
      });
    }

    renderTable();
  }

  draw();
  BB.onResize(draw);
  addEventListener("bb-theme", draw);
})();
