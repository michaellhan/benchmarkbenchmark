/* BenchmarkBenchmark — shared helpers (no framework; d3 for scales/axes). */
(function () {
  const body = document.body;
  const BASE = body.dataset.base || "./";
  const VER = body.dataset.ver || "dev";
  const cache = {};

  const BB = (window.BB = {
    base: BASE,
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
    // ----- categories: 12 fine categories fold into 4 colour groups + neutral (see dataviz rules: never cycle hues)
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
    f(v, d = 2) { return v == null || Number.isNaN(v) ? "–" : (+v).toFixed(d); },
    pct(v, d = 0) { return v == null ? "–" : (100 * v).toFixed(d) + "%"; },
    pts(v, d = 1) { return v == null ? "–" : (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(d); },
    yr(s) { return s ? s.slice(0, 4) : "–"; },
    date(s) { if (!s) return "–"; const d = new Date(s + "T00:00:00Z"); return d.toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" }); },
    esc(s) { return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); },
    benchUrl(id) { return `${BASE}b/${encodeURIComponent(id)}/`; },
    meter(v, color) {
      if (v == null) return `<span class="na">–</span>`;
      return `<span class="meter"><i style="width:${Math.max(2, Math.min(100, 100 * v))}%;${color ? "background:" + color : ""}"></i></span>`;
    },
    statusHtml(s) {
      if (!s) return `<span class="na">–</span>`;
      const label = { active: "Active", "near-saturation": "Near saturation", saturated: "Saturated" }[s] || s;
      return `<span class="status ${s}"><i></i>${label}</span>`;
    },
    // ----- tooltip
    tip: null,
    showTip(html, ev) {
      if (!BB.tip) { BB.tip = document.createElement("div"); BB.tip.className = "tip"; document.body.appendChild(BB.tip); }
      BB.tip.innerHTML = html;
      BB.tip.style.display = "block";
      const w = BB.tip.offsetWidth, h = BB.tip.offsetHeight;
      let x = ev.clientX + 14, y = ev.clientY + 14;
      if (x + w > innerWidth - 8) x = ev.clientX - w - 14;
      if (y + h > innerHeight - 8) y = ev.clientY - h - 14;
      BB.tip.style.left = x + "px"; BB.tip.style.top = y + "px";
    },
    hideTip() { if (BB.tip) BB.tip.style.display = "none"; },
    seg(el, options, value, onChange) {
      el.classList.add("seg");
      el.innerHTML = options.map(([v, l]) => `<button data-v="${v}" class="${v === value ? "on" : ""}">${l}</button>`).join("");
      el.addEventListener("click", (e) => {
        const b = e.target.closest("button"); if (!b) return;
        el.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
        onChange(b.dataset.v);
      });
    },
    symbol(shape, size = 64) {
      const t = { circle: d3.symbolCircle, square: d3.symbolSquare, triangle: d3.symbolTriangle, diamond: d3.symbolDiamond, cross: d3.symbolCross }[shape] || d3.symbolCircle;
      return d3.symbol(t, size)();
    },
    groupLegend(el) {
      el.innerHTML = BB.GROUPS.map((g) => `<span><svg width="12" height="12" viewBox="-6 -6 12 12"><path d="${BB.symbol(g.shape, 50)}" fill="${g.color}"/></svg>${g.label}</span>`).join("");
    },
    timeAxis(x, W) {
      const [a, b] = x.domain(), yrs = (b - a) / 3.15576e10;
      const ax = d3.axisBottom(x);
      if (yrs > 2.5) return ax.ticks(d3.utcYear.every(yrs > 9 ? 2 : 1)).tickFormat(d3.utcFormat("%Y"));
      return ax.ticks(Math.max(3, Math.floor(W / 90))).tickFormat(d3.utcFormat("%b %Y"));
    },
    width(el) { return Math.max(280, el.clientWidth || el.parentNode.clientWidth || 600); },
  });

  function setParam(k, v) {
    const u = new URL(location.href);
    u.searchParams.set(k, v);
    history.replaceState(null, "", u);
  }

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
})();
