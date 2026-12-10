/* Benchmark profile page */
(async function () {
  const id = document.body.dataset.bench;
  const [prof, idx] = await Promise.all([BB.load(`bench/${id}.json`), BB.load("index.json")]);
  const names = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b.name]));
  const nm = (b) => names[b] || b;
  const meta = prof.meta;
  const pops = Object.keys(prof.metrics).filter((p) => prof.metrics[p]);
  let pop = pops.includes(BB.pop) ? BB.pop : pops[0];
  const S = prof.score_cols.reduce((o, k, i) => ((o[k] = i), o), {});
  const scores = prof.scores.map((r) => ({ id: r[S.model_id], name: r[S.name], org: r[S.org], rel: r[S.release] ? new Date(r[S.release] + "T00:00:00Z") : null,
    v: r[S.value], se: r[S.se], frontier: r[S.frontier], open: r[S.open] }));
  const isFrac = meta.scale === "fraction";
  const fmtV = (v) => (v == null ? "–" : isFrac ? BB.pct(v, 1) : BB.f(v, 0));

  BB.seg(document.getElementById("pop"), pops.map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });

  // static header bits
  document.getElementById("meta").innerHTML = [
    BB.CAT_LABEL[meta.category] || meta.category,
    meta.release_date ? `released ${BB.date(meta.release_date)}` : null,
    meta.n_items ? `${(+meta.n_items).toLocaleString()} items` : null,
    meta.answer_format ? meta.answer_format.replace(/_/g, " ") : null,
    meta.paper_url ? `<a href="${BB.esc(meta.paper_url)}" rel="noopener">paper</a>` : null,
  ].filter(Boolean).join(" · ");

  function inPop(s) { return pop === "all" || (pop === "frontier" ? s.frontier : s.open); }

  function draw() {
    const m = prof.metrics[pop] || {};
    const comp = m.components || {};
    // score box
    const nRanked = idx.benchmarks.filter((b) => b.pops[pop] && b.pops[pop].bb != null).length;
    document.getElementById("scorebox").innerHTML = m.bb_score == null
      ? `<div class="l">BB score · ${BB.POP_LABEL[pop]}</div><div class="v na">–</div><div class="l">Not enough data for a composite (needs 4 of 6 properties)</div>`
      : `<div class="l">BB score · ${BB.POP_LABEL[pop]}</div><div class="v">${Math.round(m.bb_score)}</div>
         <div class="l">Rank ${m.rank} of ${nRanked}${m.rank_range ? ` <span title="90% range under weight and measurement uncertainty">(range ${m.rank_range[0]}–${m.rank_range[1]})</span>` : ""}</div>`;

    // component cards
    const pv = (m.predictive || {});
    const pvp = pv.partial || {}, pva = pv.all || {}, pvq = pv.pre_exposure || {}, pve = pv.reasoning_era || {};
    const sens = [pvq.rho != null ? `models released before each target: ${BB.f(pvq.rho)}` : null, pve.rho != null ? `reasoning-era models only: ${BB.f(pve.rho)}` : null].filter(Boolean);
    const r = m.resolution || {}, s = m.saturation || {}, u = m.unique || {}, it = m.items || {}, ct = m.contamination || {};
    const card = (key, label, value, detail) => `<div class="comp"><div class="l">${label}</div>
      <div class="v">${value == null ? '<span class="na">–</span>' : Math.round(100 * value)}</div>${BB.meter(value)}<div class="d" style="margin-top:6px">${detail}</div></div>`;
    document.getElementById("comps").innerHTML = [
      card("predictive", "Forward validity", comp.predictive,
        pvp.rho != null ? `ρ = ${BB.f(pvp.rho)} [${BB.f(pvp.lo)}, ${BB.f(pvp.hi)}] with ${pvp.k} later benchmarks, release date partialled out (raw ρ ${BB.f(pva.rho)}${sens.length ? "; " + sens.join("; ") : ""})` : "No later benchmark shares enough models with it yet"),
      card("resolution", "Frontier resolution", comp.resolution,
        r.n_frontier ? `${r.tiers_frontier} statistically distinct tier${r.tiers_frontier === 1 ? "" : "s"} among the top ${r.n_frontier} recent models; median SE ${isFrac ? BB.pct(r.frontier_median_se, 1) : BB.f(r.frontier_median_se, 1)}` : "Too few recent models"),
      card("headroom", "Headroom", comp.headroom,
        s.status ? `${BB.statusHtml(s.status)} · best ${fmtV(s.frontier_raw)}${s.saturation_year ? ` · 95% of ceiling ≈ ${Math.floor(s.saturation_year)}${s.saturation_year_lo ? ` (${Math.floor(s.saturation_year_lo)}–${Math.floor(s.saturation_year_hi)})` : ""}` : ""}` : (meta.scale === "elo" ? "Relative rating: cannot saturate" : "–")),
      card("reliability", "Reliability", comp.reliability,
        it.split_half != null ? `Split-half ${BB.f(it.split_half)} over ${it.items} items × ${it.item_models} models; ${BB.pct(it.frac_items_low_discrimination)} of items barely discriminate` : r.sampling_reliability != null ? `Sampling reliability from item count (SNR ${BB.f(r.snr, 1)})` : "No item count or standard errors"),
      card("unique", "Unique signal", comp.unique,
        u.r2_oos != null ? `Other benchmarks predict ${BB.pct(Math.max(0, u.r2_oos))} of its variance out of sample (noise ceiling ${BB.pct(u.latent_reliability)})` : "Not estimable"),
      card("contamination", "Contamination resistance", comp.contamination,
        ct.basis && ct.basis.length ? `Based on: ${ct.basis.join(", ")}` : "No design or evidence data"),
    ].join("");

    timeChart(m);
    historyChart();
    forwardChart();
    neighbors();
    contamination(m);
    crossSource(m);
    topModels();
  }

  // ---------------------------------------------------------------- scores over time + frontier + projection
  function timeChart(m) {
    const el = document.getElementById("time");
    el.innerHTML = "";
    const pts = scores.filter((d) => d.rel && d.v != null);
    if (!pts.length) { el.innerHTML = `<p class="muted">No dated scores.</p>`; return; }
    const W = BB.width(el), H = 320, mg = { l: 46, r: 16, t: 10, b: 30 };
    const x = d3.scaleUtc().domain(d3.extent(pts, (d) => d.rel)).nice().range([mg.l, W - mg.r]);
    const sat = m.saturation || {};
    let xmax = x.domain()[1];
    if (sat.saturation_year && sat.status !== "saturated") {
      const sy = new Date(Date.UTC(Math.floor(sat.saturation_year), Math.round((sat.saturation_year % 1) * 12), 1));
      const cap = new Date(+x.domain()[1] + 2.5 * 3.15576e10);
      if (sy > xmax) { xmax = sy > cap ? cap : sy; x.domain([x.domain()[0], xmax]).nice(); }
    }
    const yext = isFrac ? [0, 1] : d3.extent(pts, (d) => d.v);
    const y = d3.scaleLinear().domain(yext).nice().range([H - mg.b, mg.t]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(BB.timeAxis(x, W));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(isFrac ? d3.format(".0%") : d3.format("~s")));
    if (isFrac && meta.chance) svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(meta.chance)).attr("y2", y(meta.chance))
      .attr("stroke", "var(--axis)").attr("stroke-dasharray", "3 3");
    if (isFrac && meta.chance) svg.append("text").attr("x", W - mg.r).attr("y", y(meta.chance) - 4).attr("text-anchor", "end").text("chance");
    const ceil = sat.ceiling;
    if (isFrac && ceil && ceil < 1) {
      const c = (meta.chance || 0) + (1 - (meta.chance || 0)) * ceil;
      svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(c)).attr("y2", y(c)).attr("stroke", "var(--critical)").attr("stroke-dasharray", "2 4");
      svg.append("text").attr("x", mg.l + 4).attr("y", y(c) - 4).text(`ceiling (est. label errors ${BB.pct(1 - ceil, 0)})`);
    }
    // frontier step for current population
    const pp = pts.filter(inPop).sort((a, b) => a.rel - b.rel);
    let best = -Infinity; const fr = [];
    pp.forEach((d) => { if (d.v > best) { best = d.v; fr.push(d); } });
    if (fr.length) {
      fr.push({ rel: x.domain()[1] > new Date() ? new Date() : x.domain()[1], v: best });
      svg.append("path").datum(fr).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2)
        .attr("d", d3.line().curve(d3.curveStepAfter).x((d) => x(d.rel)).y((d) => y(d.v)));
    }
    // logistic projection of the frontier
    if (sat.logit_rate_per_year && isFrac && sat.status !== "saturated") {
      const L = sat.ceiling, ch = meta.chance || 0, rate = sat.logit_rate_per_year;
      const tsat = sat.saturation_year;
      const icpt = Math.log(0.95 / 0.05) - rate * (tsat - 2020);
      const t0 = 2020 + (+d3.min(fr, (d) => d.rel) - Date.UTC(2020, 0, 1)) / 3.15576e10;
      const line = d3.range(t0, Math.min(tsat + 0.5, 2035), 0.05).map((t) => {
        const cc = L / (1 + Math.exp(-(rate * (t - 2020) + icpt)));
        return { rel: new Date(Date.UTC(2020, 0, 1) + (t - 2020) * 3.15576e10), v: ch + (1 - ch) * cc };
      }).filter((d) => d.rel <= x.domain()[1]);
      svg.append("path").datum(line).attr("fill", "none").attr("stroke", "var(--ink-2)").attr("stroke-width", 1.5).attr("stroke-dasharray", "5 4")
        .attr("d", d3.line().x((d) => x(d.rel)).y((d) => y(d.v)));
    }
    const g = svg.append("g");
    g.selectAll("circle").data(pts.sort((a, b) => inPop(a) - inPop(b))).join("circle")
      .attr("cx", (d) => x(d.rel)).attr("cy", (d) => y(d.v)).attr("r", (d) => (inPop(d) ? 4 : 3))
      .attr("fill", (d) => (inPop(d) ? "var(--s1)" : "var(--neutral)")).attr("fill-opacity", (d) => (inPop(d) ? 0.85 : 0.35))
      .attr("stroke", "var(--surface)").attr("stroke-width", 1.5)
      .on("mousemove", (ev, d) => BB.showTip(`<b>${BB.esc(d.name)}</b><br><span class="k">${BB.esc(d.org || "")} · ${BB.date(d.rel.toISOString().slice(0, 10))}</span><br>${fmtV(d.v)}${d.se ? ` ± ${isFrac ? (196 * d.se).toFixed(1) + " pts" : BB.f(1.96 * d.se, 0)}` : ""}`, ev))
      .on("mouseleave", BB.hideTip);
    document.getElementById("time-legend").innerHTML =
      `<span><i style="background:var(--s1)"></i>${BB.POP_LABEL[pop]}</span><span><i style="background:var(--neutral)"></i>other models</span>
       <span><i class="ln" style="background:var(--ink)"></i>best so far</span>${sat.logit_rate_per_year && sat.status !== "saturated" ? `<span><i class="ln" style="background:var(--ink-2)"></i>logistic projection</span>` : ""}`;
  }

  // ---------------------------------------------------------------- BB score history
  function historyChart() {
    const el = document.getElementById("hist");
    el.innerHTML = "";
    const h = prof.history[pop] || {};
    const pts = Object.entries(h).filter(([, v]) => v && v.bb != null).map(([d, v]) => ({ d: new Date(d + "T00:00:00Z"), v: v.bb }));
    if (pts.length < 2) { el.innerHTML = `<p class="muted">Not enough history for this population.</p>`; return; }
    const W = BB.width(el), H = 200, mg = { l: 36, r: 12, t: 10, b: 28 };
    const x = d3.scaleUtc().domain(d3.extent(pts, (d) => d.d)).range([mg.l, W - mg.r]);
    const y = d3.scaleLinear().domain([0, 100]).range([H - mg.b, mg.t]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(BB.timeAxis(x, W));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4));
    svg.append("path").datum(pts).attr("fill", "none").attr("stroke", "var(--s1)").attr("stroke-width", 2).attr("d", d3.line().x((d) => x(d.d)).y((d) => y(d.v)));
    svg.selectAll("circle").data(pts).join("circle").attr("cx", (d) => x(d.d)).attr("cy", (d) => y(d.v)).attr("r", 4).attr("fill", "var(--s1)")
      .attr("stroke", "var(--surface)").attr("stroke-width", 2)
      .on("mousemove", (ev, d) => BB.showTip(`${BB.date(d.d.toISOString().slice(0, 10))}<br><b>BB score ${Math.round(d.v)}</b>`, ev)).on("mouseleave", BB.hideTip);
  }

  // ---------------------------------------------------------------- forward validity per later benchmark
  function forwardChart() {
    const el = document.getElementById("fwd");
    el.innerHTML = "";
    const rows = (prof.forward[pop] || []).map((r) => ({ t: r[0], n: r[1], rho: r[2], rp: r[3], lag: r[4] })).sort((a, b) => b.rho - a.rho);
    if (!rows.length) { el.innerHTML = `<p class="muted">No later-released benchmark shares at least 8 models with it in this population.</p>`; return; }
    const show = rows.slice(0, 30);
    const W = BB.width(el), rowH = 20, mg = { l: Math.min(220, W * 0.4), r: 60, t: 22, b: 8 };
    const H = mg.t + mg.b + show.length * rowH;
    const x = d3.scaleLinear().domain([Math.min(-0.2, d3.min(show, (d) => Math.min(d.rho, d.rp ?? 1))), 1]).range([mg.l, W - mg.r]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("class", "grid").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(5).tickSize(-(H - mg.t)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(5));
    svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", mg.t - 6).attr("y2", H).attr("stroke", "var(--axis)");
    const g = svg.selectAll("g.r").data(show).join("g").attr("transform", (d, i) => `translate(0,${mg.t + i * rowH + rowH / 2})`);
    g.append("text").attr("x", mg.l - 8).attr("dy", "0.32em").attr("text-anchor", "end").text((d) => (nm(d.t).length > 30 ? nm(d.t).slice(0, 29) + "…" : nm(d.t)))
      .style("cursor", "pointer").on("click", (ev, d) => (location.href = BB.benchUrl(d.t)));
    g.append("line").attr("x1", (d) => x(Math.min(d.rho, d.rp ?? d.rho))).attr("x2", (d) => x(Math.max(d.rho, d.rp ?? d.rho))).attr("stroke", "var(--axis)").attr("stroke-width", 2);
    g.append("circle").attr("cx", (d) => x(d.rho)).attr("r", 4.5).attr("fill", "var(--s1)");
    g.filter((d) => d.rp != null).append("circle").attr("cx", (d) => x(d.rp)).attr("r", 4.5).attr("fill", "var(--surface)").attr("stroke", "var(--s2)").attr("stroke-width", 2);
    g.append("text").attr("x", W - mg.r + 6).attr("dy", "0.32em").text((d) => `n=${d.n}`);
    g.append("rect").attr("x", 0).attr("y", -rowH / 2).attr("width", W).attr("height", rowH).attr("fill", "transparent")
      .on("mousemove", (ev, d) => BB.showTip(`<b>${BB.esc(nm(d.t))}</b><br>released ${Math.round(d.lag / 30.4)} months later<br>Spearman ρ ${BB.f(d.rho)}<br>release date partialled ${BB.f(d.rp)}<br>${d.n} shared models`, ev))
      .on("mouseleave", BB.hideTip);
    document.getElementById("fwd-legend").innerHTML = `<span><i style="background:var(--s1)"></i>Spearman ρ</span><span><i style="background:var(--surface);border:2px solid var(--s2);width:9px;height:9px"></i>model release date partialled out</span>` +
      (rows.length > show.length ? `<span>showing top ${show.length} of ${rows.length}</span>` : "");
    const nov = (prof.metrics[pop] || {}).novelty_at_release;
    document.getElementById("novelty").innerHTML = nov && nov.few_shot_5 != null
      ? `When it was released, the ${nov.n_predictors} benchmarks that already existed predicted its model ranking with ρ = ${BB.f(nov.few_shot_5)} (5 calibration models; ${BB.f(nov.zero_shot)} with none). <b>Novelty at release: ${Math.round(100 * nov.novelty)}</b>.`
      : `Not enough overlap with earlier benchmarks to measure how predictable it was at release.`;
  }

  function neighbors() {
    const el = document.getElementById("nb");
    const nb = (prof.neighbors || []).find((x) => x.pop === pop);
    if (!nb) { el.innerHTML = `<p class="muted">Not enough overlap.</p>`; return; }
    const row = (r) => `<tr><td><a href="${BB.benchUrl(r[0])}">${BB.esc(nm(r[0]))}</a></td><td class="num">${BB.f(r[1])}</td><td class="num muted">${r[2]}</td></tr>`;
    el.innerHTML = `<table class="mini"><thead><tr><th>Most similar</th><th>ρ</th><th>n</th></tr></thead><tbody>${nb.nearest.map(row).join("")}</tbody></table>
      <table class="mini" style="margin-top:12px"><thead><tr><th>Least similar</th><th>ρ</th><th>n</th></tr></thead><tbody>${nb.farthest.slice().reverse().map(row).join("")}</tbody></table>`;
  }

  function contamination(m) {
    const el = document.getElementById("cont");
    const ct = m.contamination || {};
    const d = ct.design;
    let h = "";
    const LAB = { secret_test: "Test items are not public", dynamic_refresh: "Refreshed with new items", canary_string: "Canary string", contamination_checks: "Authors report a contamination analysis" };
    if (d) {
      h += `<h3>Design rubric <span class="muted" style="font-weight:400">(a rubric, not a measurement)</span></h3>` +
        Object.keys(LAB).map((k) => k in d.parts ? `<div class="check"><span class="${d.parts[k] ? "y" : "n"}">${d.parts[k] ? "✓" : "✗"}</span>${LAB[k]}</div>` : `<div class="check"><span class="n">?</span><span class="muted">${LAB[k]}: unknown</span></div>`).join("");
    }
    const lit = ct.literature;
    if (lit && lit.mean_gap != null) h += `<h3>Measured inflation in the literature</h3><p>Original items score <b>${BB.pts(lit.mean_gap)} points</b> higher than clean or rewritten items on average (${lit.n} measurement${lit.n === 1 ? "" : "s"}; max ${BB.pts(lit.max_gap)}).</p>`;
    const ov = ct.overperformance;
    if (ov) h += `<h3>Post-release overperformance</h3><p>Models trained after this benchmark was public score <b>${ov.diff_sd >= 0 ? "+" : "−"}${Math.abs(ov.diff_sd).toFixed(2)} SD</b> [${BB.f(ov.lo)}, ${BB.f(ov.hi)}] relative to what their other benchmarks predict, compared with models trained before it existed (${ov.n_exposed} vs ${ov.n_unexposed} models, p = ${ov.p < 0.001 ? "<0.001" : BB.f(ov.p, 3)}).</p>`;
    const ev = prof.contamination_evidence || [];
    if (ev.length) h += `<table class="mini"><thead><tr><th>Evidence</th><th>Model</th><th>Original</th><th>Clean</th><th>Source</th></tr></thead><tbody>${ev.slice(0, 25).map((e) =>
      `<tr><td>${BB.esc((e.evidence_type || "").replace(/_/g, " "))}</td><td>${BB.esc(e.model || "")}</td><td class="num">${BB.esc(e.value_original ?? "")}</td><td class="num">${BB.esc(e.value_clean ?? "")}</td><td>${e.source_url ? `<a href="${BB.esc(e.source_url)}" rel="noopener">link</a>` : ""}</td></tr>`).join("")}</tbody></table>`;
    el.innerHTML = h || `<p class="muted">No contamination information.</p>`;
  }

  function crossSource(m) {
    const el = document.getElementById("xsrc");
    const x = m.cross_source || {};
    let h = "";
    if (x.vendor_gap != null) h += `<p>On ${x.vendor_pairs} models scored by both their developer and an independent evaluator, developer-reported numbers are <b>${BB.pts(x.vendor_gap)} points</b> (± ${(196 * x.vendor_gap_se).toFixed(1)}) ${x.vendor_gap >= 0 ? "higher" : "lower"}; rank agreement ρ = ${BB.f(x.vendor_rank_agreement)}.</p>`;
    if (x.source_rank_agreement != null) h += `<p>Independent evaluators agree on model ranking with ρ = ${BB.f(x.source_rank_agreement)} (mean absolute difference ${isFrac ? (100 * x.source_mean_abs_diff).toFixed(1) + " pts" : BB.f(x.source_mean_abs_diff, 1)}, ${x.source_pairs} paired scores).</p>`;
    h += `<table class="mini"><thead><tr><th>Source</th><th>Scores</th><th>Developer-reported</th></tr></thead><tbody>${prof.sources.map((s) =>
      `<tr><td>${BB.esc(s.source)}</td><td class="num">${s.n}</td><td>${s.vendor ? "some" : "no"}</td></tr>`).join("")}</tbody></table>`;
    el.innerHTML = h;
  }

  function topModels() {
    const el = document.getElementById("top");
    const rows = scores.filter(inPop).filter((d) => d.v != null).sort((a, b) => b.v - a.v).slice(0, 15);
    el.innerHTML = `<table class="mini"><thead><tr><th>Model</th><th>Developer</th><th>Released</th><th>Score</th></tr></thead><tbody>${rows.map((d) =>
      `<tr><td>${BB.esc(d.name)}</td><td>${BB.esc(d.org || "")}</td><td>${d.rel ? BB.date(d.rel.toISOString().slice(0, 10)) : "–"}</td><td class="num">${fmtV(d.v)}${d.se ? ` <span class="muted">± ${isFrac ? (196 * d.se).toFixed(1) : BB.f(1.96 * d.se, 0)}</span>` : ""}</td></tr>`).join("")}</tbody></table>`;
  }

  // metadata
  const kv = [["Benchmark id", `<code>${BB.esc(meta.bench_id)}</code>`], ["Category", BB.CAT_LABEL[meta.category] || meta.category],
    ["Released", meta.release_date ? BB.date(meta.release_date) : null], ["Test items", meta.n_items], ["Answer format", meta.answer_format],
    ["Chance level", meta.chance != null ? BB.pct(meta.chance) : null], ["Human baseline", meta.human_baseline],
    ["Label error rate (est.)", meta.label_error != null ? BB.pct(meta.label_error, 1) + (meta.label_error_source ? ` (<a href="${BB.esc(meta.label_error_source)}" rel="noopener">source</a>)` : "") : null],
    ["Variant of", meta.version_of ? `<a href="${BB.benchUrl(meta.version_of)}">${BB.esc(nm(meta.version_of))}</a>` : null],
    ["Known issues", meta.known_flaws ? BB.esc(meta.known_flaws) + (meta.known_flaws_source ? ` (<a href="${BB.esc(meta.known_flaws_source)}" rel="noopener">source</a>)` : "") : null],
    ["Licence", meta.license], ["Also called", meta.aliases ? BB.esc(String(meta.aliases).split("|").slice(0, 8).join(", ")) : null]]
    .filter(([, v]) => v != null && v !== "");
  document.getElementById("kv").innerHTML = kv.map(([k, v]) => `<div>${k}</div><div>${v}</div>`).join("");
  document.getElementById("dl").href = `${BB.base}data/bench/${id}.json`;

  draw();
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(draw, 150); });
  addEventListener("bb-theme", draw);
})();
