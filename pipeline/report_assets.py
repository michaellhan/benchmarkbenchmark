"""Figures and numbers for the technical report, computed from the site's data files.

Writes report/generated.tex (macros \\bbN..., tables) and report/fig_*.pdf. Usage:
    .venv/bin/python pipeline/report_assets.py [--data build/site/data]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "report"
# categorical slots in fixed order (same groups and hues as the site)
GROUP_OF = {"knowledge": "knowledge", "reasoning": "knowledge", "language": "knowledge", "multilingual": "knowledge",
            "math": "math", "science": "math", "code": "code", "agents": "code", "agentic": "code", "tool_use": "code",
            "chat": "chat", "instruction_following": "chat", "preference": "chat", "safety": "other"}
GROUPS = ["knowledge", "math", "code", "chat", "other"]
COLORS = {"knowledge": "#2a6fdb", "math": "#d9822b", "code": "#1f9e74", "chat": "#b04fbf", "other": "#8a8f98"}
MARKERS = {"knowledge": "o", "math": "s", "code": "^", "chat": "D", "other": "v"}

plt.rcParams.update({"font.family": "serif", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.edgecolor": "#888",
                     "axes.titlesize": 9, "legend.frameon": False, "figure.dpi": 150, "savefig.bbox": "tight"})


def grp(cat):
    return GROUP_OF.get(str(cat or "").lower(), "other")


def tex_escape(s):
    return (str(s).replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")
            .replace("#", r"\#").replace("$", r"\$").replace("^", r"\^{}").replace("τ", r"$\tau$").replace("²", r"$^2$"))


def f2(x, nd=2):
    return "--" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "build" / "site" / "data"))
    a = ap.parse_args()
    D = Path(a.data)
    idx = json.loads((D / "index.json").read_text())
    tmp = json.loads((D / "temporal.json").read_text())
    B = pd.DataFrame(idx["benchmarks"])
    name = dict(zip(B["bench_id"], B["name"]))
    macros = {}

    def mac(k, v):
        macros[k] = v

    c = idx.get("counts", {})
    for k, v in c.items():
        mac("bbN" + "".join(w.capitalize() for w in str(k).split("_")), f"{int(v):,}" if isinstance(v, (int, float)) else str(v))
    mac("bbNSources", str(len(idx.get("sources", {}))))
    mac("bbDataThrough", str(idx.get("data_through", "")))

    # ---- sources table
    srcs = sorted(idx.get("sources", {}).items(), key=lambda kv: -kv[1])
    top, rest = srcs[:18], srcs[18:]
    def src_label(k):
        return f"Developer reports ({k[7:].capitalize()})" if k.startswith("vendor_") else k.replace("_", " ")
    lines = [f"{tex_escape(src_label(k))} & {v:,} \\\\" for k, v in top]
    if rest:
        lines.append(f"{len(rest)} other sources & {sum(v for _, v in rest):,} \\\\")
    (REP / "table_sources.tex").write_text("\n".join(lines) + "\n")

    pop = "frontier"
    fb = [(b.get("pops") or {}).get(pop) or {} for b in idx["benchmarks"]]
    st_ = [p.get("status") for p in fb if p.get("status")]
    mac("bbNSaturated", str(sum(s_ == "saturated" for s_ in st_)))
    mac("bbNWithStatus", str(len(st_)))
    tiers = [p.get("tiers") for p in fb if p.get("tiers") is not None]
    mac("bbNTwoTier", str(sum(t <= 2 for t in tiers)))
    mac("bbNWithTiers", str(len(tiers)))
    gaps = [p.get("vendor_gap") for p in fb if p.get("vendor_gap") is not None]
    if gaps:
        mac("bbVendorGap", f"{100 * float(np.median(gaps)):+.1f}".replace("-", "$-$"))
        mac("bbVendorN", str(len(gaps)))
    rows = []
    for _, r in B.iterrows():
        p = (r["pops"] or {}).get(pop) or {}
        rows.append({"id": r["bench_id"], "name": r["name"], "cat": r["category"], "rel": r["release_date"], **{k: p.get(k) for k in
                     ("bb", "rank", "rank_range", "pv", "pv_raw", "uniq", "novelty", "status", "n", "tiers", "g", "vendor_gap")},
                     **{f"c_{k}": (p.get("c") or {}).get(k) for k in ("predictive", "resolution", "headroom", "reliability", "unique", "contamination")}})
    R = pd.DataFrame(rows)
    ranked = R[R["rank"].notna()].sort_values("rank")
    mac("bbNRanked", str(len(ranked)))
    mac("bbNWithPV", str(int(R["pv"].notna().sum())))

    # ---- table: top 20 (frontier)
    lines = []
    for _, r in ranked.head(20).iterrows():
        rr = r["rank_range"] or [r["rank"], r["rank"]]
        cs = " & ".join("--" if pd.isna(r[f"c_{k}"]) else f"{100 * r[f'c_{k}']:.0f}" for k in
                        ("predictive", "resolution", "headroom", "reliability", "unique", "contamination"))
        lines.append(f"{int(r['rank'])} & {tex_escape(r['name'])} & {int(rr[0])}--{int(rr[1])} & {r['bb']:.0f} & {cs} \\\\")
    (REP / "table_top.tex").write_text("\n".join(lines) + "\n")

    # ---- forward validity: partial vs raw
    pv = R.dropna(subset=["pv", "pv_raw"])
    if len(pv):
        mac("bbPVMedian", f2(pv["pv"].median()))
        mac("bbPVRawMedian", f2(pv["pv_raw"].median()))
        mac("bbPVDropMedian", f2((pv["pv_raw"] - pv["pv"]).median()))

    # ---- forecasting summary
    T = pd.DataFrame(tmp[pop]["targets"])
    if len(T):
        mac("bbNTargets", str(len(T)))
        for col, k in (("zero_shot", "Zero"), ("few_shot_5", "FiveShot"), ("few_shot_10", "TenShot"),
                       ("baseline_release_date", "BaseDate"), ("baseline_log_compute", "BaseCompute")):
            if col in T:
                mac(f"bbFc{k}", f2(T[col].median()))
        if {"few_shot_5", "baseline_release_date"} <= set(T.columns):
            ok = T.dropna(subset=["few_shot_5", "baseline_release_date"])
            mac("bbFcBeatDate", f"{int((ok['few_shot_5'] > ok['baseline_release_date']).sum())} of {len(ok)}")
        # figure: per-target forecast accuracy vs release date
        fig, ax = plt.subplots(figsize=(6.6, 2.6))
        T["rd"] = pd.to_datetime(T["release_date"])
        for col, lab, colr, mk in (("few_shot_5", "Few-shot (5 models revealed)", "#2a6fdb", "o"),
                                   ("zero_shot", "Zero-shot (general factor)", "#1f9e74", "^"),
                                   ("baseline_release_date", "Baseline: newer is better", "#8a8f98", "s")):
            if col in T:
                ax.scatter(T["rd"], T[col], s=14, marker=mk, color=colr, label=lab, linewidths=0.6, edgecolors="white", zorder=3)
        ax.axhline(0, color="#888", lw=0.6)
        ax.set_ylabel("Spearman ρ, predicted vs actual")
        ax.set_ylim(-1, 1)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=7.5)
        fig.savefig(REP / "fig_forecast.pdf")
        plt.close(fig)

    # ---- paired comparison per population: zero-shot g vs release-date and compute baselines
    rng = np.random.default_rng(0)
    for pp in ("frontier", "open", "all"):
        Tp = pd.DataFrame(tmp.get(pp, {}).get("targets") or [])
        if not len(Tp):
            continue
        P = pp.capitalize()
        mac(f"bbFc{P}N", str(len(Tp)))
        for col, k in (("zero_shot", "Zero"), ("few_shot_10", "TenShot"), ("baseline_release_date", "BaseDate"),
                       ("baseline_log_compute", "BaseCompute")):
            if col in Tp:
                mac(f"bbFc{P}{k}", f2(Tp[col].median()))
        for base, bk in (("baseline_release_date", "Date"), ("baseline_log_compute", "Compute")):
            if {"zero_shot", base} <= set(Tp.columns):
                ok = Tp.dropna(subset=["zero_shot", base])
                d = (ok["zero_shot"] - ok[base]).values
                if len(d) >= 5:
                    bs = np.array([rng.choice(d, len(d)).mean() for _ in range(4000)])
                    m_ = lambda x: f"{x:+.2f}".replace("-", "$-$")
                    mac(f"bbFc{P}Vs{bk}", m_(d.mean()))
                    mac(f"bbFc{P}Vs{bk}CI", f"[{m_(np.percentile(bs, 2.5))}, {m_(np.percentile(bs, 97.5))}]")
                    mac(f"bbFc{P}Vs{bk}Win", f"{int((d > 0).sum())} of {len(d)}")

    # ---- importance table (incremental forward value)
    I = pd.DataFrame(tmp[pop].get("importance") or [])
    if len(I):
        I = I[I["k"] >= 3].sort_values("delta", ascending=False)
        lines = []
        for _, r in I.head(10).iterrows():
            ci = f"[{f2(r.get('lo'), 3)}, {f2(r.get('hi'), 3)}]" if "lo" in r and pd.notna(r.get("lo")) else ""
            lines.append(f"{tex_escape(name.get(r['bench_id'], r['bench_id']))} & {r['delta']:+.3f} & {ci} & {int(r['k'])} \\\\")
        (REP / "table_importance.tex").write_text("\n".join(lines) + "\n")

    # ---- map: unique vs forward validity
    mp = R.dropna(subset=["pv", "uniq"])
    if len(mp):
        fig, ax = plt.subplots(figsize=(4.6, 3.6))
        for g in GROUPS:
            s = mp[mp["cat"].map(grp) == g]
            if len(s):
                ax.scatter(s["uniq"], s["pv"], s=10 + 2 * np.sqrt(s["n"].fillna(10)), marker=MARKERS[g], color=COLORS[g],
                           label=g.capitalize(), edgecolors="white", linewidths=0.6, alpha=0.9, zorder=3)
        lab = pd.concat([mp.nlargest(5, "pv"), mp.nlargest(4, "uniq"), mp.nsmallest(3, "pv")]).drop_duplicates("id")
        for _, r in lab.iterrows():
            ax.annotate(r["name"], (r["uniq"], r["pv"]), fontsize=6.5, xytext=(3, 2), textcoords="offset points", color="#333")
        ax.set_xlabel("Unique signal (share of reliable variance others can't predict)")
        ax.set_ylabel("Forward validity (partial ρ)")
        ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0))
        fig.savefig(REP / "fig_map.pdf")
        plt.close(fig)
        mac("bbMapCorr", f2(float(mp[["uniq", "pv"]].corr(method="spearman").iloc[0, 1])))

    # ---- component correlations: does design rubric / reliability predict forward validity
    cc = R[["c_predictive", "c_resolution", "c_headroom", "c_reliability", "c_unique", "c_contamination"]].corr(method="spearman")
    (REP / "table_compcorr.tex").write_text("\n".join(
        " & ".join([k.replace("c_", "").capitalize()] + [f2(cc.loc[k, j]).replace("-", "$-$") for j in cc.columns]) + r" \\" for k in cc.index) + "\n")

    # ---- saturation timelines for well-known benchmarks
    picks = [b for b in ("mmlu", "gsm8k", "humaneval", "gpqa_diamond", "math", "swe_bench_verified", "hle", "arc_agi_2") if (D / "bench" / f"{b}.json").exists()]
    if picks:
        fig, ax = plt.subplots(figsize=(6.6, 2.8))
        pal = ["#2a6fdb", "#d9822b", "#1f9e74", "#b04fbf", "#c23b3b", "#5b6abf", "#8a6d3b", "#3b8a86"]
        for col, b in zip(pal, picks):
            bj = json.loads((D / "bench" / f"{b}.json").read_text())
            if bj["meta"].get("scale") != "fraction":
                continue
            sd = pd.DataFrame(bj["scores"], columns=bj["score_cols"]).dropna(subset=["release", "value"])
            sd = sd.assign(r=pd.to_datetime(sd["release"])).sort_values("r")
            sd["best"] = sd["value"].cummax()
            rec = sd[sd["best"] > sd["best"].shift(fill_value=-1)]
            x, y = list(rec["r"]) + [pd.Timestamp(idx.get("data_through") or sd["r"].max())], list(rec["best"]) + [rec["best"].iloc[-1]]
            ax.step(x, y, where="post", color=col, lw=1.6, label=bj["meta"]["name"])
        ax.set_ylabel("Best score so far")
        ax.set_ylim(0, 1.02)
        ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
        fig.savefig(REP / "fig_saturation.pdf")
        plt.close(fig)

    (REP / "generated.tex").write_text("% generated by pipeline/report_assets.py; do not edit\n" + "\n".join(
        f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(macros.items())) + "\n")
    print(f"wrote {len(macros)} macros and figures to {REP}")


if __name__ == "__main__":
    main()
