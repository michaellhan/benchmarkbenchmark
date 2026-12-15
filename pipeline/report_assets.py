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


def sgn(x, nd=2):
    """Signed number with a real minus sign."""
    if round(abs(x), nd) == 0:
        return f"{0:.{nd}f}"
    return f"{x:+.{nd}f}".replace("-", "$-$")


def iqr(x):
    q = x.quantile([.25, .75])
    return f"[{f2(q.iloc[0])}, {f2(q.iloc[1])}]".replace("-", "$-$")


def paired(d, rng, n=4000):
    """Mean paired difference with a percentile bootstrap over targets: (estimate, CI, wins) as TeX strings."""
    d = np.asarray(d, float)
    bs = np.array([rng.choice(d, len(d)).mean() for _ in range(n)])
    return sgn(d.mean()), f"[{sgn(np.percentile(bs, 2.5))}, {sgn(np.percentile(bs, 97.5))}]", f"{int((d > 0).sum())} of {len(d)}"


SRC_NAMES = {"openllm_v1": "Open LLM Leaderboard v1", "openllm_v2": "Open LLM Leaderboard v2", "lmarena": "LMArena", "epoch": "Epoch AI",
             "livebench": "LiveBench", "bfcl": "BFCL", "gaia": "GAIA", "helm": "HELM", "openai": "OpenAI", "deepseek": "DeepSeek",
             "nvidia": "NVIDIA", "xai": "xAI", "moonshot": "Moonshot AI"}
POP_LABEL = {"frontier": "Frontier", "open": "Open-weights", "all": "All models"}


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
        if k.startswith("vendor_"):
            return f"Developer reports ({SRC_NAMES.get(k[7:], k[7:].capitalize())})"
        return SRC_NAMES.get(k, k.replace("_", " "))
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
        for q, k in ((0, "Min"), (10, "PTen"), (90, "PNinety"), (100, "Max")):
            mac(f"bbVendorGap{k}", sgn(100 * np.percentile(gaps, q), 1))
    # benchmarks released in the last full calendar year: share already saturated or projected to saturate within a year
    yr = int(str(idx.get("data_through"))[:4]) - 1
    ys = [p.get("status") for b, p in zip(idx["benchmarks"], fb) if p.get("status") and str(b.get("release_date") or "").startswith(str(yr))]
    mac("bbSatYear", str(yr))
    mac("bbSatYearN", str(len(ys)))
    mac("bbSatYearSaturated", str(sum(x == "saturated" for x in ys)))
    mac("bbSatYearDone", str(sum(x in ("saturated", "near-saturation") for x in ys)))
    rows = []
    for _, r in B.iterrows():
        p = (r["pops"] or {}).get(pop) or {}
        rows.append({"id": r["bench_id"], "name": r["name"], "cat": r["category"], "rel": r["release_date"], **{k: p.get(k) for k in
                     ("bb", "rank", "rank_range", "pv", "pv_raw", "uniq", "novelty", "status", "n", "tiers", "g", "vendor_gap")},
                     **{f"c_{k}": (p.get("c") or {}).get(k) for k in ("predictive", "resolution", "headroom", "reliability", "unique", "contamination")}})
    R = pd.DataFrame(rows)
    ranked = R[R["rank"].notna()].sort_values("rank")
    mac("bbNRanked", str(len(ranked)))
    mac("bbRankWidth", f"{(ranked['rank_range'].str[1] - ranked['rank_range'].str[0]).median():.0f}")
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

    # ---- forward validity by population, with the sensitivity analyses
    M = pd.read_csv(D / "benchmark_metrics.csv")
    lines = []
    for pp in ("frontier", "open", "all"):
        x = M[M["population"] == pp]
        raw, par = x["fwd_all_rho"].dropna(), x["fwd_partial_rho"].dropna()
        pre, era = x["fwd_pre_exposure_rho"].dropna(), x["fwd_reasoning_era_rho"].dropna()
        sig = int((x["fwd_partial_lo"] > 0).sum())
        lines.append(f"{POP_LABEL[pp]} & {idx['pop_sizes'][pp]:,} & {len(par)} & {x['fwd_all_k'].median():.0f} & {f2(raw.median())} {iqr(raw)} & "
                     f"{f2(par.median())} {iqr(par)} & {100 * sig / max(len(par), 1):.0f}\\% & {f2(pre.median())} ({len(pre)}) & {f2(era.median())} ({len(era)}) \\\\")
        if pp == "frontier":
            mac("bbPVIQR", iqr(par)); mac("bbPVRawIQR", iqr(raw)); mac("bbPVExclZero", f"{sig} of {len(par)}")
            mac("bbPVPreMedian", f2(pre.median())); mac("bbPVEraMedian", f2(era.median()))
        mac(f"bbPop{pp.capitalize()}", f"{idx['pop_sizes'][pp]:,}")
        mac(f"bbPV{pp.capitalize()}Partial", f2(par.median())); mac(f"bbPV{pp.capitalize()}Raw", f2(raw.median()))
    (REP / "table_fwd.tex").write_text("\n".join(lines) + "\n")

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
        for col, lab, colr, mk in (("few_shot_5", "Few-shot, $K=5$", "#2a6fdb", "o"),
                                   ("zero_shot", "Zero-shot (general ability $g$)", "#1f9e74", "^"),
                                   ("baseline_release_date", "Baseline: model release date", "#8a8f98", "s")):
            if col in T:
                ax.scatter(T["rd"], T[col], s=14, marker=mk, color=colr, label=lab, linewidths=0.6, edgecolors="white", zorder=3)
        ax.axhline(0, color="#888", lw=0.6)
        ax.set_ylabel(r"Spearman $\rho$, forecast vs. observed")
        ax.set_xlabel("Release date of target benchmark")
        ax.set_ylim(-1, 1)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=7.5)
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
                    est, ci, win = paired(d, rng)
                    mac(f"bbFc{P}Vs{bk}", est)
                    mac(f"bbFc{P}Vs{bk}CI", ci)
                    mac(f"bbFc{P}Vs{bk}Win", win)
                    if bk == "Compute":
                        mac(f"bbFc{P}ComputeN", str(len(d)))

    # ---- few-shot forecasts against the release-date baseline on the same targets
    rng2 = np.random.default_rng(1)
    lines = []
    for pp in ("frontier", "open", "all"):
        Tp = pd.DataFrame(tmp.get(pp, {}).get("targets") or [])
        for j, K in enumerate((5, 10)):
            ok = Tp.dropna(subset=[f"few_shot_{K}", "baseline_release_date", "zero_shot"])
            est, ci, win = paired(ok[f"few_shot_{K}"] - ok["baseline_release_date"], rng2)
            lines.append(f"{POP_LABEL[pp] if j == 0 else ''} & {K} & {len(ok)} & {f2(ok[f'few_shot_{K}'].median())} & {f2(ok['zero_shot'].median())} & "
                         f"{f2(ok['baseline_release_date'].median())} & {est} {ci} & {win.split(' ')[0]} \\\\")
            mac(f"bbShot{pp.capitalize()}{'Five' if K == 5 else 'Ten'}", est)
    (REP / "table_fewshot.tex").write_text("\n".join(lines) + "\n")

    # ---- information sets (pipeline/report_robustness.py)
    rb = REP / "robustness.json"
    if rb.exists():
        J = json.loads(rb.read_text())
        if J["data_through"] != idx.get("data_through"):
            raise SystemExit(f"report/robustness.json is for {J['data_through']}, the site data for {idx.get('data_through')}: "
                             "rerun pipeline/report_robustness.py")
        rng3 = np.random.default_rng(2)
        lines = []
        for pp in ("frontier", "open", "all"):
            P = pp.capitalize()
            mac(f"bbDateG{P}", f2(J["date_ability_rho"][pp]["rho"])); mac(f"bbDateG{P}N", str(J["date_ability_rho"][pp]["n"]))
            strict_ids = {t["bench_id"] for t in J[pp]["strict"]}
            for j, (key, lab, mk) in enumerate((("any", "All scored", "Any"), ("prior_models", "Released before target", "Prior"), ("strict", "Strict real-time", "Strict"))):
                X = pd.DataFrame(J[pp][key]).dropna(subset=["zero_shot", "baseline_release_date"])
                est, ci, win = paired(X["zero_shot"] - X["baseline_release_date"], rng3)
                lines.append(f"{POP_LABEL[pp] if j == 0 else ''} & {lab} & {len(X)} & {X['n'].median():.0f} & {f2(X['zero_shot'].median())} & "
                             f"{f2(X['baseline_release_date'].median())} & {est} {ci} & {win.split(' ')[0]} & {f2(X['zero_shot_partial'].median())} \\\\")
                for k, v in (("N", str(len(X))), ("Zero", f2(X["zero_shot"].median())), ("Date", f2(X["baseline_release_date"].median())), ("Diff", est), ("CI", ci),
                             ("Win", win), ("Partial", f2(X["zero_shot_partial"].median())), ("Models", f"{X['n'].median():.0f}"),
                             ("PartialPos", f"{100 * (X['zero_shot_partial'] > 0).mean():.0f}\\%")):
                    mac(f"bbInfo{P}{mk}{k}", v)
                if key != "strict":
                    S = X[X["bench_id"].isin(strict_ids)]
                    est, ci, win = paired(S["zero_shot"] - S["baseline_release_date"], rng3)
                    mac(f"bbInfo{P}{mk}SameDate", f2(S["baseline_release_date"].median()))
                    mac(f"bbInfo{P}{mk}SameDiff", est); mac(f"bbInfo{P}{mk}SameCI", ci); mac(f"bbInfo{P}{mk}SameN", str(len(S)))
            if pp != "all":
                lines.append(r"\addlinespace")
        (REP / "table_info.tex").write_text("\n".join(lines) + "\n")

    # ---- importance table (incremental forward value)
    I = pd.DataFrame(tmp[pop].get("importance") or [])
    if len(I):
        I = I[I["k"] >= 3].sort_values("delta", ascending=False)
        mac("bbImpN", str(len(I)))
        mac("bbImpPos", str(int((I["lo"] > 0).sum())))
        mac("bbImpNeg", str(int((I["hi"] < 0).sum())))
        mac("bbImpMedian", sgn(I["delta"].median(), 3))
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
        placed = []
        for _, r in lab.iterrows():
            if any(abs(r["uniq"] - u) < 0.25 and abs(r["pv"] - v) < 0.05 for u, v in placed):
                continue  # the label would sit on top of another one
            placed.append((r["uniq"], r["pv"]))
            ax.annotate(r["name"], (r["uniq"], r["pv"]), fontsize=6.5, xytext=(3, 2), textcoords="offset points", color="#333")
        ax.set_xlabel("Unique signal $U_b$ (share of reliable variance)")
        ax.set_ylabel(r"Forward validity (partial $\hat\rho$)")
        ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0))
        fig.savefig(REP / "fig_map.pdf")
        plt.close(fig)
        mac("bbMapCorr", f2(float(mp[["uniq", "pv"]].corr(method="spearman").iloc[0, 1])).replace("-", "$-$"))
        mac("bbMapN", str(len(mp)))

    # ---- component correlations: does design rubric / reliability predict forward validity
    cc = R[["c_predictive", "c_resolution", "c_headroom", "c_reliability", "c_unique", "c_contamination"]].corr(method="spearman")
    CLAB = {"c_predictive": "Forward validity", "c_resolution": "Resolution", "c_headroom": "Headroom", "c_reliability": "Reliability",
            "c_unique": "Unique signal", "c_contamination": "Contamination res."}
    (REP / "table_compcorr.tex").write_text("\n".join(
        " & ".join([CLAB[k]] + [f2(cc.loc[k, j]).replace("-", "$-$") for j in cc.columns]) + r" \\" for k in cc.index) + "\n")

    # ---- table: saturation of widely used benchmarks (frontier)
    ST = {"saturated": "saturated", "near-saturation": "near", "active": "active"}
    F = M[M["population"] == "frontier"].set_index("bench_id")
    # are the benchmarks with the most frontier coverage the saturated ones? (top quartile by models scored vs the rest)
    cov = F[F["sat_status"].notna() & F["sat_headroom"].notna()].sort_values("res_n_models", ascending=False, kind="stable")
    q4 = len(cov) // 4
    for k, part in (("Top", cov.iloc[:q4]), ("Rest", cov.iloc[q4:])):
        mac(f"bbCovSat{k}", f"{100 * (part['sat_status'] == 'saturated').mean():.0f}\\%")
    lines = []
    for b in ("mmlu", "math", "gpqa_diamond", "swe_bench_verified", "hle", "arc_agi_2", "aime_2026", "frontiermath_tier4_v2"):
        if b not in F.index or pd.isna(F.loc[b, "sat_frontier_cc"]):
            continue
        q = F.loc[b]
        yrs = "--" if pd.isna(q["sat_saturation_year"]) else f"{q['sat_saturation_year']:.1f} [{q['sat_saturation_year_lo']:.1f}, {q['sat_saturation_year_hi']:.1f}]"
        ti = "--" if pd.isna(q["res_tiers_frontier"]) else f"{q['res_tiers_frontier']:.0f}"
        rd = str(B.set_index("bench_id").loc[b, "release_date"])[:7]
        lines.append(f"{tex_escape(name[b])} & {rd} & {100 * q['sat_frontier_cc']:.1f} & {100 * q['sat_ceiling']:.1f} & {ST.get(q['sat_status'], q['sat_status'])} & {yrs} & {ti} \\\\")
    (REP / "table_sat.tex").write_text("\n".join(lines) + "\n")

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
        ax.set_ylabel("Best recorded score")
        ax.set_xlabel("Model release date")
        ax.set_ylim(0, 1.02)
        ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.18))
        fig.savefig(REP / "fig_saturation.pdf")
        plt.close(fig)

    (REP / "generated.tex").write_text("% generated by pipeline/report_assets.py; do not edit\n" + "\n".join(
        f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(macros.items())) + "\n")
    print(f"wrote {len(macros)} macros and figures to {REP}")


if __name__ == "__main__":
    main()
