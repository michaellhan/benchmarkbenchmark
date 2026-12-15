/* BenchmarkBenchmark — shared helpers (no framework; d3 for scales/axes). */
(function () {
  const body = document.body;
  const BASE = body.dataset.base || "./";
  const VER = body.dataset.ver || "dev";
  const cache = {};

  const ICONS = {
    check: `<svg class="ic" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.2 8.4 6.5 11.7 12.8 4.8"/></svg>`,
    cross: `<svg class="ic" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 4.5 11.5 11.5M11.5 4.5 4.5 11.5"/></svg>`,
    unknown: `<svg class="ic" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="8" r="5.8"/><path d="M6.4 6.3a1.7 1.7 0 1 1 2.2 1.6c-.45.2-.6.5-.6 1"/><circle cx="8" cy="11.2" r="0.6" fill="currentColor" stroke="none"/></svg>`,
    arrowUp: `<svg class="sort-ic" width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 6.5 5 3.5l2.5 3"/></svg>`,
    arrowDown: `<svg class="sort-ic" width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 3.5 5 6.5l2.5-3"/></svg>`,
    sortIdle: `<svg class="sort-ic idle" width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4 5 2l2 2M3 6l2 2 2-2"/></svg>`,
    chevronRight: `<svg class="ic" width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5 10.5 8 6 12.5"/></svg>`,
    chev: `<svg class="chev" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6.5 8 10.5l4-4"/></svg>`,
    external: `<svg class="ic" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6.5 3.5H3.5v9h9v-3M9.5 2.5h4v4M13.5 2.5 7 9"/></svg>`,
  };

  const BB = (window.BB = {
    base: BASE,
    icons: ICONS,
    phone: matchMedia("(max-width: 760px)"), // keep in step with the phone breakpoint in bb.css
    load(name) {
      if (!cache[name]) cache[name] = fetch(`${BASE}data/${name}?v=${VER}`).then((r) => {
        if (!r.ok) throw new Error(`${name}: ${r.status}`);
        return r.json();
      });
      return cache[name];
    },
    // ----- shared state (population, as-of date) persists across pages
    get pop() { return new URLSearchParams(location.search).get("pop") || localStorage.getItem("bb-pop") || "frontier"; },
    set pop(v) { localStorage.setItem("bb-pop", v); setParam("pop", v); },
    POP_LABEL: { frontier: "Frontier", open: "Open-weights", all: "All models" },
    // ----- categories: 12 fine categories fold into 4 colour groups + neutral
    GROUPS: [
      { key: "knowledge", label: "Knowledge & reasoning", cats: ["knowledge", "reasoning", "multilingual"], color: "var(--s1)", shape: "circle" },
      { key: "math", label: "Math", cats: ["math"], color: "var(--s2)", shape: "square" },
      { key: "code", label: "Code & agents", cats: ["code", "agentic"], color: "var(--s3)", shape: "triangle" },
      { key: "chat", label: "Chat & preference", cats: ["preference", "instruction_following"], color: "var(--s7)", shape: "diamond" },
      { key: "other", label: "Other", cats: [], color: "var(--neutral)", shape: "cross" },
    ],
    group(cat) { return BB.GROUPS.find((g) => g.cats.includes(cat)) || BB.GROUPS[BB.GROUPS.length - 1]; },
    CAT_LABEL: { knowledge: "Knowledge", reasoning: "Reasoning", math: "Math", code: "Code", agentic: "Agentic",
      long_context: "Long context", multimodal: "Multimodal", safety: "Safety", instruction_following: "Instruction following",
      preference: "Preference", multilingual: "Multilingual", other: "Other" },
    // ----- formatting
    f(v, d = 2) { return v == null || Number.isNaN(v) ? "–" : (+v).toFixed(d).replace("-", "−"); },
    pct(v, d = 0) { return v == null ? "–" : (100 * v).toFixed(d) + "%"; },
    pts(v, d = 1) { return v == null ? "–" : (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(d); },
    yr(s) { return s ? s.slice(0, 4) : "–"; },
    date(s) { if (!s) return "–"; const d = new Date(s + "T00:00:00Z"); return d.toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" }); },
    esc(s) { return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); },
    benchUrl(id) { return `${BASE}b/${encodeURIComponent(id)}/`; },
    // "Ranking match" is the site's plain name for Spearman correlation: 1 = same order, 0 = unrelated
    orderLike(r) {
      return r >= 0.8 ? "almost the same order as" : r >= 0.5 ? "a similar order to" : r >= 0.25 ? "a loosely similar order to" : r > -0.25 ? "an order mostly unrelated to" : "nearly the opposite order to";
    },
    tier(v) {
      if (v == null) return "";
      if (v >= 0.65) return "tier-hi";
      if (v >= 0.38) return "tier-mid";
      return "tier-lo";
    },
    meter(v, cls) {
      if (v == null) return `<span class="meter empty" aria-hidden="true"></span>`;
      const t = cls || BB.tier(v);
      const pct = Math.max(2, Math.min(100, 100 * v));
      return `<span class="meter ${t}" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></span>`;
    },
    statusHtml(s) {
      if (!s) return `<span class="na">–</span>`;
      const label = { active: "Has room", "near-saturation": "Nearly maxed out", saturated: "Maxed out" }[s] || s;
      return `<span class="status ${s}"><i></i><span>${label}</span></span>`;
    },
    // ----- tooltip
    tip: null,
    showTip(html, ev) {
      if (!BB.tip) { BB.tip = document.createElement("div"); BB.tip.className = "tip"; BB.tip.setAttribute("role", "tooltip"); document.body.appendChild(BB.tip); }
      BB.tip.innerHTML = html;
      BB.tip.style.display = "block";
      const w = BB.tip.offsetWidth, h = BB.tip.offsetHeight;
      let x = ev.clientX + 14, y = ev.clientY + 14;
      if (x + w > innerWidth - 10) x = Math.max(10, ev.clientX - w - 14);
      if (y + h > innerHeight - 10) y = Math.max(10, ev.clientY - h - 14);
      BB.tip.style.left = x + "px"; BB.tip.style.top = y + "px";
    },
    hideTip() { if (BB.tip) BB.tip.style.display = "none"; },
    seg(el, options, value, onChange) {
      el.classList.add("seg");
      el.setAttribute("role", "group");
      el.innerHTML = options.map(([v, l]) => `<button type="button" data-v="${v}" class="${v === value ? "on" : ""}" aria-pressed="${v === value}">${l}</button>`).join("");
      el.addEventListener("click", (e) => {
        const b = e.target.closest("button"); if (!b) return;
        el.querySelectorAll("button").forEach((x) => {
          const on = x === b;
          x.classList.toggle("on", on);
          x.setAttribute("aria-pressed", on);
        });
        onChange(b.dataset.v);
      });
    },
    // Themed replacement for <select>. `el` is an empty .dd element; `options` are [value, label] pairs.
    // Returns an object whose .value can be read and set (setting it doesn't call onChange), like a select.
    dropdown(el, options, value, onChange) {
      const id = el.id, lab = el.dataset.label;
      el.innerHTML = `<button type="button" class="dd-btn" id="${id}-btn" aria-haspopup="listbox" aria-expanded="false" aria-labelledby="${lab} ${id}-btn"><span></span>${ICONS.chev}</button>
        <div class="dd-pop" id="${id}-pop" role="listbox" tabindex="-1" aria-labelledby="${lab}" hidden></div>`;
      const [btn, pop] = el.children;
      let i = 0, typed = "", typedAt = 0;
      const label = () => { btn.firstElementChild.textContent = (options.find(([v]) => v === value) || options[0] || ["", ""])[1]; };
      const mark = (scroll) => {
        [...pop.children].forEach((o, j) => o.classList.toggle("at", j === i));
        pop.setAttribute("aria-activedescendant", `${id}-o${i}`);
        if (scroll && pop.children[i]) pop.children[i].scrollIntoView({ block: "nearest" });
      };
      const close = (refocus) => {
        if (pop.hidden) return;
        pop.hidden = true; btn.setAttribute("aria-expanded", "false");
        if (refocus) btn.focus();
      };
      const open = () => {
        i = Math.max(0, options.findIndex(([v]) => v === value));
        pop.innerHTML = options.map(([v, l], j) => `<div class="dd-opt" role="option" id="${id}-o${j}" data-i="${j}" aria-selected="${v === value}"><span>${BB.esc(l)}</span>${v === value ? ICONS.check : ""}</div>`).join("");
        pop.hidden = false; btn.setAttribute("aria-expanded", "true");
        pop.classList.remove("up", "end");
        const r = btn.getBoundingClientRect(), h = pop.offsetHeight + 12;
        pop.classList.toggle("up", r.bottom + h > innerHeight && r.top > h);
        pop.classList.toggle("end", r.left + pop.offsetWidth > document.documentElement.clientWidth - 8);
        pop.focus({ preventScroll: true });
        pop.scrollTop = pop.children[i] ? pop.children[i].offsetTop - pop.clientHeight / 2 + 18 : 0;
        mark();
      };
      const pick = () => { const v = options[i][0], changed = v !== value; value = v; label(); close(true); if (changed) onChange(v); };
      btn.addEventListener("click", () => (pop.hidden ? open() : close()));
      btn.addEventListener("keydown", (e) => { if (/^Arrow(Down|Up)$/.test(e.key) && pop.hidden) { e.preventDefault(); open(); } });
      pop.addEventListener("click", (e) => { const o = e.target.closest(".dd-opt"); if (o) { i = +o.dataset.i; pick(); } });
      pop.addEventListener("pointermove", (e) => { const o = e.target.closest(".dd-opt"); if (o && +o.dataset.i !== i) { i = +o.dataset.i; mark(); } });
      pop.addEventListener("keydown", (e) => {
        const n = options.length, go = { ArrowDown: Math.min(n - 1, i + 1), ArrowUp: Math.max(0, i - 1), PageDown: Math.min(n - 1, i + 7), PageUp: Math.max(0, i - 7), Home: 0, End: n - 1 }[e.key];
        if (go != null) { e.preventDefault(); i = go; mark(true); return; }
        if (e.key === "Enter" || (e.key === " " && Date.now() - typedAt > 700)) { e.preventDefault(); pick(); return; }
        if (e.key === "Escape") { e.preventDefault(); close(true); return; }
        if (e.key.length !== 1 || e.metaKey || e.ctrlKey || e.altKey) return;
        e.preventDefault(); // type a few letters to jump
        typed = (Date.now() - typedAt > 700 ? "" : typed) + e.key.toLowerCase(); typedAt = Date.now();
        const hit = options.findIndex(([, l]) => l.toLowerCase().startsWith(typed));
        if (hit >= 0) { i = hit; mark(true); }
      });
      document.addEventListener("pointerdown", (e) => { if (!el.contains(e.target)) close(); });
      el.addEventListener("focusout", (e) => { if (e.relatedTarget && !el.contains(e.relatedTarget)) close(); });
      label();
      return {
        get value() { return value; },
        set value(v) { value = v; label(); },
        setOptions(o, v) { options = o; value = v; close(); label(); },
      };
    },
    symbol(shape, size = 64) {
      const t = { circle: d3.symbolCircle, square: d3.symbolSquare, triangle: d3.symbolTriangle, diamond: d3.symbolDiamond, cross: d3.symbolCross }[shape] || d3.symbolCircle;
      return d3.symbol(t, size)();
    },
    groupLegend(el) {
      el.innerHTML = BB.GROUPS.map((g) => `<span><svg width="12" height="12" viewBox="-6 -6 12 12" aria-hidden="true"><path d="${BB.symbol(g.shape, 48)}" fill="${g.color}"/></svg>${g.label}</span>`).join("");
    },
    timeAxis(x, W) {
      const [a, b] = x.domain(), yrs = (b - a) / 3.15576e10;
      const ax = d3.axisBottom(x);
      if (yrs > 2.5) return ax.ticks(d3.utcYear.every(Math.ceil((yrs * 44) / W))).tickFormat(d3.utcFormat("%Y"));
      return ax.ticks(Math.max(3, Math.floor(W / 100))).tickFormat(d3.utcFormat("%b %Y"));
    },
    // ----- shorten a label to fit `px` at roughly `ch` px per character
    fit(s, px, ch = 6.1) { const n = Math.max(6, Math.floor(px / ch)); return s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s; },
    textWidth(s, font) { const c = (BB.ruler ||= document.createElement("canvas").getContext("2d")); c.font = font; return c.measureText(s).width; },
    // redraw charts only when the width really changes (phones fire resize while scrolling)
    onResize(fn) {
      let w = innerWidth, t;
      addEventListener("resize", () => { if (innerWidth === w) return; clearTimeout(t); t = setTimeout(() => { w = innerWidth; fn(); }, 150); });
    },
    width(el) { return Math.max(240, el.clientWidth || el.parentNode.clientWidth || 600); },
    cssVar(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); },
  });

  function setParam(k, v) {
    const u = new URL(location.href);
    u.searchParams.set(k, v);
    history.replaceState(null, "", u);
  }

  // a tapped tooltip closes on the next scroll
  addEventListener("scroll", () => BB.hideTip(), { passive: true });

  // theme toggle
  const tbtn = document.getElementById("theme");
  const saved = localStorage.getItem("bb-theme");
  if (saved) document.documentElement.dataset.theme = saved;
  if (tbtn) tbtn.addEventListener("click", () => {
    const cur = document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    const next = cur === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("bb-theme", next);
    window.dispatchEvent(new Event("bb-theme"));
  });

  // Prose page enhancements: wrap markdown tables for horizontal scroll, add TOC scroll-spy & code copy button
  const article = document.querySelector("article.prose");
  if (article) {
    article.querySelectorAll("table").forEach((tbl) => {
      if (tbl.parentElement && tbl.parentElement.classList.contains("prose-table-wrap")) return;
      const w = document.createElement("div");
      w.className = "prose-table-wrap" + (tbl.querySelectorAll("thead th").length === 2 ? " two" : "");
      tbl.parentNode.insertBefore(w, tbl);
      w.appendChild(tbl);
    });
    article.querySelectorAll("pre").forEach((pre) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = "Copy";
      btn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(pre.innerText.replace(/\n?Copy$/, "").trim());
          btn.textContent = "Copied";
          btn.classList.add("copied");
          setTimeout(() => { btn.textContent = "Copy"; btn.classList.remove("copied"); }, 1600);
        } catch (e) {}
      });
      pre.style.position = "relative";
      pre.appendChild(btn);
    });
    const toc = document.querySelector("nav.toc");
    if (toc) {
      const links = [...toc.querySelectorAll("a[href^='#']")];
      const targets = links.map((a) => document.getElementById(a.getAttribute("href").slice(1))).filter(Boolean);
      if (targets.length && "IntersectionObserver" in window) {
        const setActive = (id) => links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + id));
        const obs = new IntersectionObserver((entries) => {
          const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
          if (vis.length) setActive(vis[0].target.id);
        }, { rootMargin: "-72px 0px -70% 0px", threshold: 0 });
        targets.forEach((el) => obs.observe(el));
        setActive(targets[0].id);
      }
    }
  }
})();
