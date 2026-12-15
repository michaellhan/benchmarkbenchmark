/* Benchmark profile page */
(async function () {
  const id = document.body.dataset.bench;
  const [prof, idx] = await Promise.all([BB.load(`bench/${id}.json`), BB.load("index.json")]);
  const names = Object.fromEntries(idx.benchmarks.map((b) => [b.bench_id, b.name]));
  const nm = (b) => names[b] || b;
  const COMP_LABEL = Object.fromEntries(idx.components.map((c) => [c.key, c.label]));
  const meta = prof.meta;
  const pops = Object.keys(prof.metrics).filter((p) => prof.metrics[p]);
  let pop = pops.includes(BB.pop) ? BB.pop : pops[0];
  const S = prof.score_cols.reduce((o, k, i) => ((o[k] = i), o), {});
  const scores = prof.scores.map((r) => ({
    id: r[S.model_id], name: r[S.name], org: r[S.org],
    rel: r[S.release] ? new Date(r[S.release] + "T00:00:00Z") : null,
    v: r[S.value], se: r[S.se], frontier: r[S.frontier], open: r[S.open],
  }));
  const isFrac = meta.scale === "fraction";
  const fmtV = (v) => (v == null ? "–" : isFrac ? BB.pct(v, 1) : BB.f(v, 0));

  BB.seg(document.getElementById("pop"), pops.map((p) => [p, BB.POP_LABEL[p]]), pop, (v) => { pop = v; BB.pop = v; draw(); });

  // static header pills
  const grp = BB.group(meta.category);
  const fmt = (f) => {
    if (!f || f === "other") return null;
    const mc = /^mc(\d+)$/.exec(f);
    return mc ? `${mc[1]}-way multiple choice` : ({ exact: "exact match", code_exec: "code execution", llm_judge: "LLM judge",
      human_pref: "human preference", agentic_env: "agentic environment" }[f] || f.replace(/_/g, " "));
  };
  const facts = [
    `<span><span class="cat-dot" style="background:${grp.color}" aria-hidden="true"></span>${BB.esc(BB.CAT_LABEL[meta.category] || meta.category || "Other")}</span>`,
    meta.release_date ? `<span>${BB.date(meta.release_date)}</span>` : null,
    meta.n_items ? `<span class="num">${(+meta.n_items).toLocaleString()} questions</span>` : null,
    fmt(meta.answer_format) ? `<span>${BB.esc(fmt(meta.answer_format))}</span>` : null,
    meta.paper_url ? `<span><a href="${BB.esc(meta.paper_url)}" rel="noopener" target="_blank">Paper ${BB.icons.external}</a></span>` : null,
  ].filter(Boolean);
  document.getElementById("meta").innerHTML = facts.join("");

  function inPop(s) { return pop === "all" || (pop === "frontier" ? s.frontier : s.open); }

  function draw() {
    const m = prof.metrics[pop] || {};
    const comp = m.components || {};

    // score box
    const nRanked = idx.benchmarks.filter((b) => b.pops[pop] && b.pops[pop].bb != null).length;
    document.getElementById("scorebox").innerHTML = m.bb_score == null
      ? `<div class="v na">–</div>
         <div><div class="l"><b>No BB score</b> for ${BB.POP_LABEL[pop].toLowerCase()}${pop === "all" ? "" : " models"}</div>
         <div class="l">Needs 4 of the 6 scores below</div></div>`
      : `<div class="v">${Math.round(m.bb_score)}</div>
         <div><div class="l"><b>BB score</b> out of 100</div>
         ${BB.meter(m.bb_score / 100, "primary")}
         <div class="l">Rank <b>${m.rank}</b> of ${nRanked}${m.rank_range ? ` <span title="Where its rank lands 90% of the time when I vary the weights and measurements">(90% range ${m.rank_range[0]}–${m.rank_range[1]})</span>` : ""}</div></div>`;

    // component cards
    const pv = (m.predictive || {});
    const pvp = pv.partial || {}, pva = pv.all || {}, pvq = pv.pre_exposure || {}, pve = pv.reasoning_era || {};
    const sens = [
      pva.rho != null ? `${BB.f(pva.rho)} before that adjustment` : null,
      pvq.rho != null ? `${BB.f(pvq.rho)} with only models that were already out` : null,
      pve.rho != null ? `${BB.f(pve.rho)} with only reasoning-era models` : null,
    ].filter(Boolean);
    const r = m.resolution || {}, s = m.saturation || {}, u = m.unique || {}, it = m.items || {}, ct = m.contamination || {};
    // a plain sentence first, then the numbers behind it in small print
    const card = (key, detail, fine) => {
      const value = comp[key], t = BB.tier(value);
      return `<div class="comp">
        <div class="comp-top"><div class="l">${COMP_LABEL[key]}</div><div class="v ${value == null ? "na" : t}">${value == null ? "–" : Math.round(100 * value)}</div></div>
        ${BB.meter(value, t)}
        <div class="d">${detail}</div>${fine ? `<div class="d2">${fine}</div>` : ""}
      </div>`;
    };
    const halves = (v) => (v >= 0.95 ? "almost perfectly" : v >= 0.8 ? "closely" : v >= 0.6 ? "roughly" : "poorly");
    const yrs = s.saturation_year ? `${Math.floor(s.saturation_year)}${s.saturation_year_lo && Math.floor(s.saturation_year_lo) !== Math.floor(s.saturation_year_hi) ? ` (${Math.floor(s.saturation_year_lo)} to ${Math.floor(s.saturation_year_hi)})` : ""}` : null;
    const now = +idx.data_through.slice(0, 4) + (+idx.data_through.slice(5, 7) - 1) / 12;
    const BASIS = { rubric: "how it was built", literature: "published tests for leaks", overperformance: "my own check on later models" };
    document.getElementById("comps").innerHTML = [
      pvp.rho != null
        ? card("predictive", `Tells you ${pvp.rho >= 0.6 ? "a lot" : pvp.rho >= 0.35 ? "a fair amount" : pvp.rho >= 0.15 ? "a little" : "almost nothing"} about how models rank on later benchmarks, beyond what their release dates already tell you.`,
          `Match ${BB.f(pvp.rho)} (95% range ${BB.f(pvp.lo)} to ${BB.f(pvp.hi)}) over ${pvp.k} later benchmark${pvp.k === 1 ? "" : "s"}, adjusted for release date${sens.length ? "; " + sens.join("; ") : ""}`)
        : card("predictive", "No later benchmark shares enough models with it yet."),
      r.n_frontier
        ? card("resolution", r.tiers_frontier === 1 ? `Its ${r.n_frontier} best recent models land in one group, too close to call.` : `Its ${r.n_frontier} best recent models fall into ${r.tiers_frontier} groups. Models in the same group are too close to call.`,
          r.frontier_median_se != null ? `Typical margin of error ±${isFrac ? (196 * r.frontier_median_se).toFixed(1) + " points" : BB.f(1.96 * r.frontier_median_se, 0)}` : "")
        : card("resolution", "Too few recent models to tell."),
      s.status
        ? card("headroom", `${BB.statusHtml(s.status)} · best score ${fmtV(s.frontier_raw)}`, !yrs ? "" : s.status === "saturated" ? (s.saturation_year <= now ? `Reached 95% of its highest possible score around ${yrs}` : "") : s.saturation_year > now ? `On track to reach 95% of its highest possible score around ${yrs}` : "The trend says it should have maxed out by now")
        : card("headroom", meta.scale === "elo" ? "Scores are relative to other models, so it can't max out." : "–"),
      it.split_half != null
        ? card("reliability", `Two random halves of the questions agree ${halves(it.split_half)}.`,
          `Agreement ${BB.f(it.split_half)} over ${it.items} questions and ${it.item_models} models; ${BB.pct(it.frac_items_low_discrimination)} of questions barely tell models apart`)
        : r.sampling_reliability != null ? card("reliability", "Estimated from the number of questions, since I don't have per-question results.", `Signal-to-noise ratio ${BB.f(r.snr, 1)}`)
        : card("reliability", "No question count or error bars to judge it by."),
      u.r2_oos != null
        ? card("unique", `Other benchmarks already predict ${BB.pct(Math.max(0, u.r2_oos))} of the differences between its scores.`,
          u.latent_reliability == null || u.latent_reliability >= 0.995 ? "" : u.r2_oos >= u.latent_reliability ? "That's as much as anything could predict, given how noisy it is" : `At most ${BB.pct(u.latent_reliability)} could be predicted; the rest is noise`)
        : card("unique", "Not enough data to tell."),
      card("contamination", ct.basis && ct.basis.length ? `Based on ${ct.basis.map((k) => BASIS[k] || k).join(", ").replace(/, ([^,]*)$/, " and $1")}.` : "No evidence either way."),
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
    const W = BB.width(el), H = W < 520 ? 280 : 400, mg = { l: 42, r: 12, t: 10, b: 26 };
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

    if (isFrac && meta.chance) {
      svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(meta.chance)).attr("y2", y(meta.chance))
        .attr("stroke", "var(--axis)").attr("stroke-dasharray", "3 3");
      svg.append("text").attr("x", W - mg.r).attr("y", y(meta.chance) - 5).attr("text-anchor", "end").text("random guessing");
    }
    const ceil = sat.ceiling;
    if (isFrac && ceil && ceil < 1) {
      const c = (meta.chance || 0) + (1 - (meta.chance || 0)) * ceil;
      svg.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("y1", y(c)).attr("y2", y(c)).attr("stroke", "var(--critical)").attr("stroke-dasharray", "2 4");
      svg.append("text").attr("x", mg.l + 6).attr("y", y(c) - 5).style("fill", "var(--serious-ink)").text(`highest possible (about ${BB.pct(1 - ceil, 0)} of answers are wrong)`);
    }

    // frontier step + soft wash fill
    const pp = pts.filter(inPop).sort((a, b) => a.rel - b.rel);
    let best = -Infinity; const fr = [];
    pp.forEach((d) => { if (d.v > best) { best = d.v; fr.push(d); } });
    if (fr.length) {
      fr.push({ rel: x.domain()[1] > new Date() ? new Date() : x.domain()[1], v: best });
      svg.append("path").datum(fr).attr("fill", "var(--accent)").attr("fill-opacity", 0.05)
        .attr("d", d3.area().curve(d3.curveStepAfter).x((d) => x(d.rel)).y0(H - mg.b).y1((d) => y(d.v)));
      svg.append("path").datum(fr).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2)
        .attr("d", d3.line().curve(d3.curveStepAfter).x((d) => x(d.rel)).y((d) => y(d.v)));
    }

    // logistic projection
    if (sat.logit_rate_per_year && isFrac && sat.status !== "saturated") {
      const L = sat.ceiling, ch = meta.chance || 0, rate = sat.logit_rate_per_year;
      const tsat = sat.saturation_year;
      const icpt = Math.log(0.95 / 0.05) - rate * (tsat - 2020);
      const t0 = 2020 + (+d3.min(fr, (d) => d.rel) - Date.UTC(2020, 0, 1)) / 3.15576e10;
      const line = d3.range(t0, Math.min(tsat + 0.5, 2035), 0.05).map((t) => {
        const cc = L / (1 + Math.exp(-(rate * (t - 2020) + icpt)));
        return { rel: new Date(Date.UTC(2020, 0, 1) + (t - 2020) * 3.15576e10), v: ch + (1 - ch) * cc };
      }).filter((d) => d.rel <= x.domain()[1]);
      svg.append("path").datum(line).attr("fill", "none").attr("stroke", "var(--ink-2)").attr("stroke-width", 1.6).attr("stroke-dasharray", "5 4")
        .attr("d", d3.line().x((d) => x(d.rel)).y((d) => y(d.v)));
    }

    const g = svg.append("g");
    g.selectAll("circle").data(pts.sort((a, b) => inPop(a) - inPop(b))).join("circle")
      .attr("cx", (d) => x(d.rel)).attr("cy", (d) => y(d.v)).attr("r", (d) => (inPop(d) ? 4.2 : 3))
      .attr("fill", (d) => (inPop(d) ? "var(--s1)" : "var(--neutral)")).attr("fill-opacity", (d) => (inPop(d) ? 0.85 : 0.32))
      .attr("stroke", "var(--surface)").attr("stroke-width", 1.3)
      .on("mouseenter", function () { d3.select(this).attr("r", 6.2).attr("fill-opacity", 1); })
      .on("mousemove", (ev, d) => BB.showTip(
        `<b>${BB.esc(d.name)}</b><span class="tip-meta">${BB.esc(d.org || "Unknown developer")} · ${BB.date(d.rel.toISOString().slice(0, 10))}</span>
         <div class="tip-row"><span>Score</span><strong>${fmtV(d.v)}${d.se ? ` ± ${isFrac ? (196 * d.se).toFixed(1) + " pts" : BB.f(1.96 * d.se, 0)}` : ""}</strong></div>`, ev))
      .on("mouseleave", function (ev, d) { d3.select(this).attr("r", inPop(d) ? 4.2 : 3).attr("fill-opacity", inPop(d) ? 0.85 : 0.32); BB.hideTip(); });

    document.getElementById("time-legend").innerHTML =
      `<span><i style="background:var(--s1)"></i>${BB.POP_LABEL[pop]}</span>
       <span><i style="background:var(--neutral)"></i>Other models</span>
       <span><i class="ln" style="background:var(--ink)"></i>Best so far</span>` +
      (sat.logit_rate_per_year && sat.status !== "saturated" ? `<span><i class="ln-dash"></i>Where it's heading</span>` : "");
  }

  // ---------------------------------------------------------------- BB score history
  function historyChart() {
    const el = document.getElementById("hist");
    el.innerHTML = "";
    const h = prof.history[pop] || {};
    const pts = Object.entries(h).filter(([, v]) => v && v.bb != null).map(([d, v]) => ({ d: new Date(d + "T00:00:00Z"), v: v.bb }));
    if (pts.length < 2) { el.innerHTML = `<p class="fine muted" style="margin:0">Not enough history for this group of models.</p>`; return; }
    const W = BB.width(el), H = 190, mg = { l: 32, r: 12, t: 8, b: 26 };
    const x = d3.scaleUtc().domain(d3.extent(pts, (d) => d.d)).range([mg.l, W - mg.r]);
    const y = d3.scaleLinear().domain([0, 100]).range([H - mg.b, mg.t]);
    const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("class", "grid").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W - mg.l - mg.r)).tickFormat(""));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - mg.b})`).call(BB.timeAxis(x, W));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4));
    svg.append("path").datum(pts).attr("fill", "var(--accent)").attr("fill-opacity", 0.08)
      .attr("d", d3.area().x((d) => x(d.d)).y0(H - mg.b).y1((d) => y(d.v)));
    svg.append("path").datum(pts).attr("fill", "none").attr("stroke", "var(--accent)").attr("stroke-width", 2.2)
      .attr("d", d3.line().x((d) => x(d.d)).y((d) => y(d.v)));
    svg.selectAll("circle").data(pts).join("circle").attr("cx", (d) => x(d.d)).attr("cy", (d) => y(d.v)).attr("r", 4)
      .attr("fill", "var(--accent)").attr("stroke", "var(--surface)").attr("stroke-width", 2)
      .on("mouseenter", function () { d3.select(this).attr("r", 6); })
      .on("mousemove", (ev, d) => BB.showTip(`<span class="tip-meta">${BB.date(d.d.toISOString().slice(0, 10))}</span><div class="tip-row"><span>BB score</span><strong>${Math.round(d.v)}</strong></div>`, ev))
      .on("mouseleave", function () { d3.select(this).attr("r", 4); BB.hideTip(); });
  }

  // ---------------------------------------------------------------- forward validity per later benchmark
  function forwardChart() {
    const el = document.getElementById("fwd");
    el.innerHTML = "";
    const rows = (prof.forward[pop] || []).map((r) => ({ t: r[0], n: r[1], rho: r[2], rp: r[3], lag: r[4] })).sort((a, b) => b.rho - a.rho);
    if (!rows.length) {
      el.innerHTML = `<p class="fine muted" style="margin:0">No later benchmark shares at least 8 of these models with it.</p>`;
      document.getElementById("fwd-legend").innerHTML = "";
    } else {
      const W = BB.width(el), narrow = W < 460;
      const show = rows.slice(0, narrow ? 15 : 30);
      const rowH = 22, mg = { l: narrow ? Math.round(W * 0.42) : 200, r: 44, t: 24, b: 4 };
      const H = mg.t + mg.b + show.length * rowH;
      const x = d3.scaleLinear().domain([Math.min(-0.2, d3.min(show, (d) => Math.min(d.rho, d.rp ?? 1))), 1]).range([mg.l, W - mg.r]);
      const svg = d3.select(el).append("svg").attr("width", W).attr("height", H);
      svg.append("g").attr("class", "grid").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(narrow ? 3 : 5).tickSize(-(H - mg.t)).tickFormat(""));
      svg.append("g").attr("class", "axis").attr("transform", `translate(0,${mg.t - 6})`).call(d3.axisTop(x).ticks(narrow ? 3 : 5));
      svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", mg.t - 6).attr("y2", H).attr("stroke", "var(--axis)");
      const g = svg.selectAll("g.r").data(show).join("g").attr("transform", (d, i) => `translate(0,${mg.t + i * rowH + rowH / 2})`).style("cursor", "pointer");
      const bg = g.append("rect").attr("x", 0).attr("y", -rowH / 2).attr("width", W).attr("height", rowH).attr("rx", 4).attr("fill", "transparent");
      g.append("text").attr("x", mg.l - 10).attr("dy", "0.32em").attr("text-anchor", "end").style("fill", "var(--ink)")
        .text((d) => BB.fit(nm(d.t), mg.l - 12));
      g.append("line").attr("x1", (d) => x(Math.min(d.rho, d.rp ?? d.rho))).attr("x2", (d) => x(Math.max(d.rho, d.rp ?? d.rho))).attr("stroke", "var(--axis)").attr("stroke-width", 2);
      g.append("circle").attr("cx", (d) => x(d.rho)).attr("r", 4.5).attr("fill", "var(--s1)");
      g.filter((d) => d.rp != null).append("circle").attr("cx", (d) => x(d.rp)).attr("r", 4.5).attr("fill", "var(--surface)").attr("stroke", "var(--s2)").attr("stroke-width", 2);
      g.append("text").attr("x", W - mg.r + 6).attr("dy", "0.32em").style("font-family", "var(--mono)").style("font-size", "10.5px").text((d) => d.n);
      svg.append("text").attr("x", W).attr("y", mg.t - 13).attr("text-anchor", "end").text("models");
      g.on("mouseenter", function () { d3.select(this).select("rect").attr("fill", "var(--wash)"); })
        .on("mousemove", (ev, d) => BB.showTip(
          `<b>${BB.esc(nm(d.t))}</b><span class="tip-meta">Released ${Math.round(d.lag / 30.4)} months later · ${d.n} shared models</span>
           <div class="tip-row"><span>Ranking match</span><strong>${BB.f(d.rho)}</strong></div>
           <div class="tip-row"><span>Adjusted for release date</span><strong>${BB.f(d.rp)}</strong></div>`, ev))
        .on("mouseleave", function () { d3.select(this).select("rect").attr("fill", "transparent"); BB.hideTip(); })
        .on("click", (ev, d) => (location.href = BB.benchUrl(d.t)));
      document.getElementById("fwd-legend").innerHTML =
        `<span><i style="background:var(--s1)"></i>Ranking match</span>
         <span><i style="background:var(--surface);border:2px solid var(--s2);width:9px;height:9px"></i>Adjusted for release date</span>` +
        (rows.length > show.length ? `<span class="muted">Showing top ${show.length} of ${rows.length}</span>` : "");
    }

    const nov = (prof.metrics[pop] || {}).novelty_at_release;
    document.getElementById("novelty").innerHTML = nov && nov.few_shot_5 != null
      ? `I tried to guess its ranking from the ${nov.n_predictors} benchmarks that already existed. The guess was in ${BB.orderLike(nov.few_shot_5)} the real one, so it scores <b>${Math.round(100 * nov.novelty)} out of 100</b> for newness. (Match ${BB.f(nov.few_shot_5)} when I also got to see five models' scores, ${BB.f(nov.zero_shot)} without them.)`
      : `Not enough overlap with earlier benchmarks to measure how predictable it was at release.`;
  }

  function neighbors() {
    const el = document.getElementById("nb");
    const nb = (prof.neighbors || []).find((x) => x.pop === pop);
    if (!nb) { el.innerHTML = `<p class="fine muted">Not enough overlap.</p>`; return; }
    const row = (r) => `<tr><td><a href="${BB.benchUrl(r[0])}">${BB.esc(nm(r[0]))}</a></td><td class="num">${BB.f(r[1])}</td><td class="num muted">${r[2]}</td></tr>`;
    el.innerHTML = `<div class="pair"><table class="mini"><thead><tr><th>Most similar</th><th class="num">Match</th><th class="num">Models</th></tr></thead><tbody>${nb.nearest.map(row).join("")}</tbody></table>
      <table class="mini"><thead><tr><th>Least similar</th><th class="num">Match</th><th class="num">Models</th></tr></thead><tbody>${nb.farthest.slice().reverse().map(row).join("")}</tbody></table></div>`;
  }

  function contamination(m) {
    const el = document.getElementById("cont");
    const ct = m.contamination || {};
    const d = ct.design;
    let h = "";
    const LAB = {
      secret_test: "Questions are kept private",
      dynamic_refresh: "Gets new questions over time",
      canary_string: "Marked so labs can filter it out of training data",
      contamination_checks: "Authors checked for leaks",
    };
    if (d) {
      h += `<h3 style="margin-top:4px">How it was built <span class="muted" style="font-weight:400;font-size:13px">(not a measurement)</span></h3><div class="check-list">` +
        Object.keys(LAB).map((k) => k in d.parts
          ? `<div class="check"><span class="${d.parts[k] ? "y" : "n"}">${d.parts[k] ? BB.icons.check : BB.icons.cross}</span><span>${LAB[k]}</span></div>`
          : `<div class="check"><span class="u">${BB.icons.unknown}</span><span class="muted">${LAB[k]}: unknown</span></div>`).join("") + `</div>`;
    }
    const lit = ct.literature;
    if (lit && lit.mean_gap != null) h += `<h3>What published tests found</h3><p class="fine">Models score <b>${Math.abs(100 * lit.mean_gap).toFixed(1)} points ${lit.mean_gap >= 0 ? "higher" : "lower"}</b> on the original questions than on fresh or rewritten ones, on average (${lit.n} measurement${lit.n === 1 ? "" : "s"}, biggest gap ${BB.pts(lit.max_gap)}).</p>`;
    const ov = ct.overperformance;
    if (ov) h += `<h3>Models trained after it came out</h3><p class="fine">They score <b>${ov.lo > 0 ? "higher than" : ov.hi < 0 ? "lower than" : "about what"}</b> their other benchmarks predict, compared with models trained before it existed${ov.lo > 0 ? ". That can mean leaked questions or training aimed at the test" : ""}. (${BB.f(ov.diff_sd)} standard deviations, 95% range ${BB.f(ov.lo)} to ${BB.f(ov.hi)}, ${ov.n_exposed} vs ${ov.n_unexposed} models.)</p>`;
    const ev = prof.contamination_evidence || [];
    if (ev.length) {
      const val = (k) => ev.some((e) => e[k] != null && e[k] !== "");
      const o = val("value_original"), c = val("value_clean");
      const lim = 10;
      h += `<h3>Evidence</h3><div class="scroll-x"><table class="mini"><thead><tr><th>Type</th><th>Model</th>${o ? `<th class="num">Original</th>` : ""}${c ? `<th class="num">Clean</th>` : ""}<th class="num">Source</th></tr></thead><tbody>${ev.slice(0, lim).map((e) =>
        `<tr><td>${BB.esc((e.evidence_type || "").replace(/_/g, " "))}</td><td>${BB.esc(e.model || "")}</td>${o ? `<td class="num">${BB.esc(e.value_original ?? "")}</td>` : ""}${c ? `<td class="num">${BB.esc(e.value_clean ?? "")}</td>` : ""}<td class="num">${e.source_url ? `<a href="${BB.esc(e.source_url)}" rel="noopener" target="_blank" aria-label="Source">${BB.icons.external}</a>` : ""}</td></tr>`).join("")}</tbody></table></div>` +
        (ev.length > lim ? `<p class="fine muted" style="margin:8px 0 0">First ${lim} of ${ev.length}. The rest are in the JSON file.</p>` : "");
    }
    el.innerHTML = h || `<p class="fine muted">No contamination information.</p>`;
  }

  function crossSource(m) {
    const el = document.getElementById("xsrc");
    const x = m.cross_source || {};
    let h = "";
    if (x.vendor_gap != null) h += `<p class="fine">On the ${x.vendor_pairs} models scored by both the lab that made them and an outside tester, the lab's number is <b>${Math.abs(100 * x.vendor_gap).toFixed(1)} points ${x.vendor_gap >= 0 ? "higher" : "lower"}</b> (± ${(196 * x.vendor_gap_se).toFixed(1)}). ${x.vendor_rank_agreement == null ? "" : `They rank the models in ${BB.orderLike(x.vendor_rank_agreement)} each other (match ${BB.f(x.vendor_rank_agreement)}).`}</p>`;
    if (x.source_rank_agreement != null) h += `<p class="fine">Outside testers rank the models in ${BB.orderLike(x.source_rank_agreement)} each other (match ${BB.f(x.source_rank_agreement)}). Their scores for the same model are ${isFrac ? (100 * x.source_mean_abs_diff).toFixed(1) + " points" : BB.f(x.source_mean_abs_diff, 1)} apart on average, over ${x.source_pairs} pairs.</p>`;
    const list = (title, rows) => rows.length ? `<h3>${title}</h3><ul class="srcs">${rows.sort((a, b) => b.n - a.n).map((s) =>
      `<li><span title="${BB.esc(s.source)}">${BB.esc(s.source.replace(/^vendor_/, ""))}</span><b>${s.n.toLocaleString()}</b></li>`).join("")}</ul>` : "";
    h += list("Scores from outside testers", prof.sources.filter((s) => !s.vendor)) +
      list("Scores from the labs themselves", prof.sources.filter((s) => s.vendor));
    el.innerHTML = h;
  }

  function topModels() {
    const el = document.getElementById("top");
    const rows = scores.filter(inPop).filter((d) => d.v != null).sort((a, b) => b.v - a.v).slice(0, BB.phone.matches ? 10 : 14);
    if (!rows.length) { el.innerHTML = `<p class="fine muted">No scores for this group of models.</p>`; return; }
    const day = (d) => (d.rel ? BB.date(d.rel.toISOString().slice(0, 10)) : "–");
    el.innerHTML = `<table class="mini"><thead><tr><th>Model</th><th class="opt">Developer</th><th class="opt">Released</th><th class="num">Score</th></tr></thead><tbody>${rows.map((d) =>
      `<tr><td style="font-weight:500">${BB.esc(d.name)}<span class="sub">${BB.esc(d.org || "Unknown developer")} · ${day(d)}</span></td><td class="muted opt">${BB.esc(d.org || "")}</td><td class="muted date opt">${day(d)}</td><td class="num">${fmtV(d.v)}${d.se ? ` <span class="muted">± ${isFrac ? (196 * d.se).toFixed(1) : BB.f(1.96 * d.se, 0)}</span>` : ""}</td></tr>`).join("")}</tbody></table>`;
  }

  // metadata
  const kv = [
    ["Benchmark ID", `<code>${BB.esc(meta.bench_id)}</code>`],
    ["Category", BB.CAT_LABEL[meta.category] || meta.category],
    ["Released", meta.release_date ? BB.date(meta.release_date) : null],
    ["Questions", meta.n_items ? (+meta.n_items).toLocaleString() : null],
    ["Answer format", fmt(meta.answer_format)],
    ["Score from guessing", meta.chance != null ? BB.pct(meta.chance) : null],
    ["Human score", meta.human_baseline],
    ["Wrong answers in the key (est.)", meta.label_error != null ? BB.pct(meta.label_error, 1) + (meta.label_error_source ? ` (<a href="${BB.esc(meta.label_error_source)}" rel="noopener" target="_blank">source</a>)` : "") : null],
    ["Variant of", meta.version_of ? `<a href="${BB.benchUrl(meta.version_of)}">${BB.esc(nm(meta.version_of))}</a>` : null],
    ["Known issues", meta.known_flaws ? BB.esc(meta.known_flaws) + (meta.known_flaws_source ? ` (<a href="${BB.esc(meta.known_flaws_source)}" rel="noopener" target="_blank">source</a>)` : "") : null],
    ["Licence", meta.license],
    ["Also called", meta.aliases ? BB.esc(String(meta.aliases).split("|").slice(0, 8).join(", ")) : null],
  ].filter(([, v]) => v != null && v !== "");
  document.getElementById("kv").innerHTML = kv.map(([k, v]) => `<div>${k}</div><div>${v}</div>`).join("");
  document.getElementById("dl").href = `${BB.base}data/bench/${id}.json`;

  draw();
  BB.onResize(draw);
  addEventListener("bb-theme", draw);
})();
