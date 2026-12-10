"""Compute every benchmark property for every population and snapshot date, and write the site's JSON.

    .venv/bin/python pipeline/run.py [--synthetic] [--quick] [--out site/data]

Run it under `heavy` (it fits a few thousand small factor models).
"""
from __future__ import annotations

import argparse
import json
import pickle
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bb import composite, contamination, dataset, metrics, temporal  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
POPS = ["frontier", "open", "all"]


def clean(o):
    """JSON-safe: drop private keys, NaN -> None, numpy -> python, round floats."""
    if o is pd.NaT:
        return None
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        f = float(o)
        return None if not math.isfinite(f) else round(f, 4)
    if isinstance(o, (pd.Timestamp, np.datetime64)):
        t = pd.Timestamp(o)
        return None if pd.isna(t) else t.strftime("%Y-%m-%d")
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def snapshot_dates(ds, quick=False):
    start = pd.Timestamp("2021-01-01")
    out = list(pd.date_range(start, ds.latest, freq="6MS"))
    if quick:
        out = out[-2:]
    if not out or out[-1] < ds.latest - pd.Timedelta(days=20):
        out.append(ds.latest.normalize())
    return out


def analyze(ds, pop, as_of, items_rel, cross, cont_ev, log, with_unique=True):
    """All per-benchmark metrics for one population at one date. Returns {bench_id: metrics} and extras."""
    d = dataset.at(ds, as_of)
    v = metrics.make_view(d, as_of=as_of, pop=pop)
    res, extras = {}, {}
    if v.V.shape[1] == 0:
        return res, extras
    k = lam = None
    uniq, gl = {}, {}
    if with_unique and v.V.shape[1] >= 3:
        mod, k, lam = metrics.fit_view(v)
        uniq = metrics.unique_information(v, k, lam)
        gl = metrics.g_loading(v, mod)
        extras.update(k=k, lam=lam, model=mod, view=v)
    pop_rows = np.flatnonzero(d.pop_mask(pop) & ~(d.models["release_date"].values > np.datetime64(as_of)))
    pairs = temporal.standalone(d, pop_rows)
    pv = temporal.aggregate_standalone(pairs)
    extras["pairs"] = pairs
    arena = ds.bid.get("lmarena_text")
    arena_col = None
    if arena is not None and arena in set(v.cols):
        arena_col = int(np.flatnonzero(v.cols == arena)[0])
    for j, bi in enumerate(v.cols):
        b = ds.benches.iloc[bi]
        bid = b["bench_id"]
        m = {"scale": b["scale"]}
        m["resolution"] = metrics.resolution(v, j)
        m["saturation"] = metrics.saturation(v, j)
        if j in uniq:
            m["unique"] = uniq[j]
        if j in gl:
            m["g_loading"] = gl[j]
        if bi in pv:
            m["predictive"] = pv[bi]
        if bid in items_rel:
            m["items"] = items_rel[bid]
        m["external"] = metrics.external(v, j, arena_col)
        des = contamination.design_score(b)
        lit = contamination.literature_score(cont_ev, bid) if cont_ev is not None else None
        over = contamination.overperformance(d, v, uniq, j) if uniq else None
        sc, basis = contamination.combine(des, lit, over)
        m["contamination"] = {"score": sc, "basis": basis, "design": des, "literature": lit, "overperformance": over}
        if bid in cross:
            m["cross_source"] = cross[bid]
        m["components"] = composite.components(m)
        m["bb_score"] = composite.score(m["components"])
        res[bid] = m
    return res, extras


def component_sds(m):
    """Rough per-component uncertainty for rank ranges."""
    sd = {}
    pv = (m.get("predictive") or {}).get("partial") or (m.get("predictive") or {}).get("all")
    if pv and pv.get("hi") is not None:
        sd["predictive"] = (pv["hi"] - pv["lo"]) / 3.92
    r = m.get("resolution", {})
    if r.get("n_frontier"):
        sd["resolution"] = math.sqrt(max(r.get("separability_frontier", 0.5) * (1 - r.get("separability_frontier", 0.5)), 0.01) / 10)
    s = m.get("saturation", {})
    if s.get("saturation_year_hi") is not None:
        sd["headroom"] = min((s["saturation_year_hi"] - s["saturation_year_lo"]) / 3.29 / 5, 0.3)
    sd["unique"] = 0.05
    sd["reliability"] = 0.03
    sd["contamination"] = 0.1
    return sd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-importance", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "build" / "site" / "data"))
    ap.add_argument("--write-only", action="store_true", help="rewrite outputs from the last run's checkpoint")
    ap.add_argument("--reuse-forecasts", action="store_true", help="recompute metrics, reuse the checkpoint's forecasts")
    a = ap.parse_args()
    out = Path(a.out)
    (out / "bench").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    log = lambda *x: print(f"[{time.time() - t0:6.0f}s]", *x, flush=True)  # noqa: E731

    if a.synthetic:
        ds, _ = dataset.synthetic()
        items_rel, cont_ev = {}, None
    else:
        ds = dataset.Dataset.load()
        items_rel = json.loads((ROOT / "data" / "clean" / "item_reliability.json").read_text()) \
            if (ROOT / "data" / "clean" / "item_reliability.json").exists() else {}
        ce = ROOT / "data" / "clean" / "contamination_evidence.parquet"
        cont_ev = pd.read_parquet(ce) if ce.exists() else None
    ckpt = ROOT / "build" / ("checkpoint_synthetic.pkl" if a.synthetic else "checkpoint.pkl")
    if a.write_only:
        with open(ckpt, "rb") as f:
            current, history, extras_now, forecasts, snaps, cross = pickle.load(f)
        write_outputs(ds, out, current, history, extras_now, forecasts, snaps, cross, cont_ev)
        log("done (from checkpoint)")
        return
    log(f"dataset: {len(ds.models)} models, {len(ds.benches)} benchmarks, {int((~np.isnan(ds.V)).sum())} primary scores")

    cross = {}
    for bid in ds.benches["bench_id"]:
        c = metrics.cross_source(ds.long, bid)
        if c:
            cross[bid] = c

    snaps = snapshot_dates(ds, a.quick)
    current = {}
    history = {p: {} for p in POPS}
    extras_now = {}
    for pop in POPS:
        for s in snaps:
            is_now = s == snaps[-1]
            res, ex = analyze(ds, pop, s, items_rel, cross, cont_ev, log, with_unique=True)
            history[pop][s.strftime("%Y-%m-%d")] = {
                bid: {"bb": m["bb_score"], "c": m["components"],
                      "fr": m.get("saturation", {}).get("frontier_raw"), "n": m["resolution"].get("n_models")}
                for bid, m in res.items()}
            if is_now:
                current[pop] = res
                extras_now[pop] = ex
            log(f"{pop} {s.date()}: {len(res)} benchmarks")
        comps = {bid: m["components"] for bid, m in current[pop].items()}
        sds = {bid: component_sds(m) for bid, m in current[pop].items()}
        rr = composite.rank_ranges(comps, sds)
        ranked = sorted([b for b in comps if current[pop][b]["bb_score"] is not None],
                        key=lambda b: -current[pop][b]["bb_score"])
        for r, b in enumerate(ranked, 1):
            current[pop][b]["rank"] = r
            current[pop][b]["rank_range"] = rr.get(b)

    # ---------------------------------------------------------------- temporal forecasting (headline)
    forecasts = {}
    if a.reuse_forecasts:
        with open(ckpt, "rb") as f:
            forecasts = pickle.load(f)[3]
        log("forecasts reused from checkpoint")
    for pop in POPS:
        if a.reuse_forecasts:
            fc, agg = forecasts[pop]["targets"], forecasts[pop]["importance"]
        else:
            rows = np.flatnonzero(ds.pop_mask(pop))
            fc, imp = temporal.forecast_all(ds, rows, importance=not a.no_importance)
            agg = temporal.aggregate_importance(imp)
            forecasts[pop] = {"targets": fc, "importance": agg}
        for bi, d in agg.items():
            bid = ds.benches["bench_id"].iloc[bi]
            if bid in current[pop]:
                current[pop][bid]["forward_increment"] = d
        for t, d in fc.items():
            bid = ds.benches["bench_id"].iloc[t]
            if bid in current[pop]:
                current[pop][bid]["novelty_at_release"] = {
                    "few_shot_5": d.get("few_shot_5"), "zero_shot": d.get("zero_shot"),
                    "novelty": None if d.get("few_shot_5") is None else 1 - max(d["few_shot_5"], 0), "n": d["n"],
                    "n_predictors": d["n_predictors"]}
        log(f"forecast {pop}: {len(fc)} targets")

    with open(ckpt, "wb") as f:
        pickle.dump((current, history, extras_now, forecasts, snaps, cross), f)
    write_outputs(ds, out, current, history, extras_now, forecasts, snaps, cross, cont_ev)
    log("done")


def bench_meta(b):
    keep = ["bench_id", "name", "category", "release_date", "paper_url", "n_items", "answer_format", "chance",
            "human_baseline", "label_error", "label_error_source", "test_set_public", "private_holdout",
            "dynamic_refresh", "canary_string", "version_of", "license", "notes", "scale", "known_flaws",
            "known_flaws_source", "betterbench", "aliases"]
    return {k: b.get(k) for k in keep if k in b}


def cluster_order(R):
    """Leaf order of average-linkage clustering on 1 - rho (missing pairs treated as rho = 0)."""
    from scipy.cluster.hierarchy import leaves_list, linkage, optimal_leaf_ordering
    from scipy.spatial.distance import squareform
    n = len(R)
    if n < 3:
        return list(range(n))
    D = 1 - np.nan_to_num(np.asarray(R, float), nan=0.0)
    np.fill_diagonal(D, 0)
    D = np.clip((D + D.T) / 2, 0, 2)
    Zl = linkage(squareform(D, checks=False), "average")
    return [int(i) for i in leaves_list(optimal_leaf_ordering(Zl, squareform(D, checks=False)))]


def write_outputs(ds, out, current, history, extras_now, forecasts, snaps, cross, cont_ev):
    B = ds.benches
    M = ds.models
    bench_ids = list(B["bench_id"])
    # ---------------- index.json
    rows = []
    for _, b in B.iterrows():
        bid = b["bench_id"]
        if not any(bid in current[p] for p in POPS):
            continue
        r = bench_meta(b)
        r["n_scores"] = int((~np.isnan(ds.V[:, ds.bid[bid]])).sum())
        r["pops"] = {}
        for p in POPS:
            m = current[p].get(bid)
            if not m:
                continue
            r["pops"][p] = {
                "bb": m["bb_score"], "rank": m.get("rank"), "rank_range": m.get("rank_range"), "c": m["components"],
                "status": m.get("saturation", {}).get("status"), "frontier": m.get("saturation", {}).get("frontier_raw"),
                "sat_year": m.get("saturation", {}).get("saturation_year"),
                "n": m["resolution"].get("n_models"), "tiers": m["resolution"].get("tiers_frontier"),
                "pv": ((m.get("predictive") or {}).get("partial") or {}).get("rho"),
                "pv_raw": ((m.get("predictive") or {}).get("all") or {}).get("rho"),
                "uniq": (m.get("unique") or {}).get("unique_reliable"),
                "novelty": (m.get("novelty_at_release") or {}).get("novelty"),
                "fwd": (m.get("forward_increment") or {}).get("delta"),
                "g": m.get("g_loading"),
                "vendor_gap": (m.get("cross_source") or {}).get("vendor_gap"),
            }
        rows.append(r)
    src_counts = ds.long.groupby("source").size().sort_values(ascending=False)
    index = {
        "generated": pd.Timestamp.today().strftime("%Y-%m-%d"),
        "data_through": ds.latest.strftime("%Y-%m-%d"),
        "counts": {"models": int(len(M)), "benchmarks": len(rows), "scores": int(len(ds.long)),
                   "primary_scores": int((~np.isnan(ds.V)).sum()), "sources": int(len(src_counts))},
        "sources": {k: int(v) for k, v in src_counts.items()},
        "populations": dataset.POPULATIONS,
        "pop_sizes": {p: int(ds.pop_mask(p).sum()) for p in POPS},
        "components": [{"key": k, "label": l, "weight": w, "desc": d} for k, l, w, d in composite.COMPONENTS],
        "snapshots": [s.strftime("%Y-%m-%d") for s in snaps],
        "benchmarks": rows,
    }
    (out / "index.json").write_text(json.dumps(clean(index), separators=(",", ":")))
    (out / "history.json").write_text(json.dumps(clean(history), separators=(",", ":")))

    # ---------------- map.json: correlation matrix + factor loadings + axes
    mp = {}
    for p in POPS:
        ex = extras_now.get(p, {})
        v = ex.get("view")
        if v is None:
            continue
        R, N = metrics.pairwise(v)
        ids = [B["bench_id"].iloc[c] for c in v.cols]
        Vl = ex["model"]["V"]
        mp[p] = {"ids": ids, "R": R, "N": N, "loadings": Vl[:, :3], "k": ex["k"], "order": cluster_order(R)}
    (out / "map.json").write_text(json.dumps(clean(mp), separators=(",", ":")))

    # ---------------- temporal.json
    tj = {}
    for p in POPS:
        fc = forecasts[p]["targets"]
        tj[p] = {"targets": [dict(bench_id=B["bench_id"].iloc[t], release_date=B["release_date"].iloc[t],
                                  **{k: v for k, v in d.items() if k != "predictors"}) for t, d in fc.items()],
                 "importance": [dict(bench_id=B["bench_id"].iloc[i], **d) for i, d in forecasts[p]["importance"].items()]}
        pairs = extras_now[p].get("pairs")
        if pairs is not None and len(pairs):
            tj[p]["pairs"] = [[B["bench_id"].iloc[r.pred], B["bench_id"].iloc[r.target], r.n, r.rho, r.rho_partial, r.lag_days]
                              for r in pairs.itertuples()]
        bl = temporal.baseline_release_date(ds, np.flatnonzero(ds.pop_mask(p)))
        tj[p]["baseline_release_date"] = {B["bench_id"].iloc[j]: {"rho": r, "n": n} for j, (r, n) in bl.items()}
    (out / "temporal.json").write_text(json.dumps(clean(tj), separators=(",", ":")))

    # ---------------- per-benchmark profiles
    mname = M["model_id"].values
    for bid in bench_ids:
        if not any(bid in current[p] for p in POPS):
            continue
        b = B.iloc[ds.bid[bid]]
        j = ds.bid[bid]
        o = ~np.isnan(ds.V[:, j])
        scores = []
        for i in np.flatnonzero(o):
            mm = M.iloc[i]
            scores.append([mname[i], mm.get("display_name", mname[i]), mm.get("org"), mm["release_date"],
                           ds.V[i, j], ds.SE[i, j], int(bool(mm.get("is_frontier") == 1)),
                           int(bool(mm.get("open_weights") == 1))])
        alt = ds.long[ds.long["bench_id"] == bid]
        prof = {"meta": bench_meta(b), "metrics": {p: current[p].get(bid) for p in POPS},
                "scores": scores,
                "score_cols": ["model_id", "name", "org", "release", "value", "se", "frontier", "open"],
                "sources": alt.groupby("source").agg(n=("value", "size"), vendor=("vendor_reported", "max")).reset_index().to_dict("records"),
                "alt": alt[["model_id", "source", "value", "setting", "vendor_reported", "source_url"]].head(3000).values.tolist()}
        if cont_ev is not None:
            ce = cont_ev[cont_ev["benchmark_id"] == bid]
            prof["contamination_evidence"] = ce.to_dict("records")
        # nearest neighbours (all population, correlation on overlapping models)
        nb = []
        for p in POPS:
            if p in mp and bid in mp[p]["ids"]:
                a = mp[p]["ids"].index(bid)
                Rr = np.array(mp[p]["R"], float)[a]
                Nn = np.array(mp[p]["N"])[a]
                cand = [(mp[p]["ids"][x], Rr[x], int(Nn[x])) for x in range(len(Rr)) if x != a and np.isfinite(Rr[x])]
                cand.sort(key=lambda t: -t[1])
                nb.append({"pop": p, "nearest": cand[:8], "farthest": cand[-5:]})
        prof["neighbors"] = nb
        fwd = {}
        for p in POPS:
            pairs = extras_now[p].get("pairs")
            if pairs is not None and len(pairs):
                g = pairs[pairs["pred"] == j]
                fwd[p] = [[B["bench_id"].iloc[r.target], r.n, r.rho, r.rho_partial, r.lag_days] for r in g.itertuples()]
                g2 = pairs[pairs["target"] == j]
                fwd[p + "_as_target"] = [[B["bench_id"].iloc[r.pred], r.n, r.rho, r.rho_partial, r.lag_days] for r in g2.itertuples()]
        prof["forward"] = fwd
        prof["history"] = {p: {s: h.get(bid) for s, h in history[p].items() if h.get(bid)} for p in POPS}
        (out / "bench" / f"{bid}.json").write_text(json.dumps(clean(prof), separators=(",", ":")))

    # ---------------- downloads
    flat = []
    for p in POPS:
        for bid, m in current[p].items():
            row = {"population": p, "bench_id": bid, "bb_score": m["bb_score"], "rank": m.get("rank")}
            row.update({f"c_{k}": v for k, v in m["components"].items()})
            row.update({f"res_{k}": v for k, v in m["resolution"].items()})
            row.update({f"sat_{k}": v for k, v in m["saturation"].items() if not isinstance(v, (list, dict))})
            for k in ("r2_oos", "unique", "unique_reliable", "latent_reliability"):
                row[f"uniq_{k}"] = (m.get("unique") or {}).get(k)
            pv = m.get("predictive") or {}
            for kk in ("all", "partial", "pre_exposure", "reasoning_era"):
                for k in ("rho", "lo", "hi", "k"):
                    row[f"fwd_{kk}_{k}"] = (pv.get(kk) or {}).get(k)
            flat.append(row)
    pd.DataFrame(flat).to_csv(out / "benchmark_metrics.csv", index=False)
    long = ds.long.copy()
    long.to_csv(out / "scores.csv", index=False)


if __name__ == "__main__":
    main()
